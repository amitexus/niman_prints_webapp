
import { NextRequest, NextResponse } from "next/server";

const BACKEND_URL = process.env.BACKEND_API_URL;

type RouteContext = {
  params: Promise<{ id: string }>;
};

async function backendFetch(
  request: NextRequest,
  endpoint: string,
  method: "GET" | "PUT" | "DELETE",
  body?: unknown
) {
  if (!BACKEND_URL) {
    throw new Error("Backend API URL is not configured.");
  }

  const accessToken = request.cookies.get("np_access_token")?.value;
  const refreshToken = request.cookies.get("np_refresh_token")?.value;

  if (!accessToken && !refreshToken) {
    return NextResponse.json(
      { detail: "Please log in again." },
      { status: 401 }
    );
  }

  async function send(token: string) {
    return fetch(`${BACKEND_URL}/api/v1${endpoint}`, {
      method,
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      ...(body !== undefined
        ? { body: JSON.stringify(body) }
        : {}),
      cache: "no-store",
    });
  }

  let backendResponse: Response | null = null;

  if (accessToken) {
    backendResponse = await send(accessToken);
  }

  let newAccessToken: string | undefined;
  let expiresIn: number | undefined;

  if ((!backendResponse || backendResponse.status === 401) && refreshToken) {
    const refreshResponse = await fetch(
      `${BACKEND_URL}/api/v1/auth/refresh`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: refreshToken }),
        cache: "no-store",
      }
    );

    if (refreshResponse.ok) {
      const data = await refreshResponse.json();

      if (
        typeof data.access_token === "string" &&
        Number.isFinite(data.expires_in) &&
        data.expires_in > 0
      ) {
        const refreshedAccessToken: string = data.access_token;
        newAccessToken = refreshedAccessToken;
        expiresIn = data.expires_in;
        backendResponse = await send(refreshedAccessToken);
      }
    } else if (refreshResponse.status >= 500) {
      return NextResponse.json(
        { detail: "Authentication service is temporarily unavailable." },
        { status: 503 }
      );
    }
  }

  if (!backendResponse) {
    return NextResponse.json(
      { detail: "Session expired. Please log in again." },
      { status: 401 }
    );
  }

  const responseData = await backendResponse.json().catch(() => ({
    detail: "Invalid response from backend.",
  }));

  const result = NextResponse.json(responseData, {
    status: backendResponse.status,
  });

  if (newAccessToken && expiresIn) {
    result.cookies.set("np_access_token", newAccessToken, {
      httpOnly: true,
      secure: process.env.NODE_ENV === "production",
      sameSite: "lax",
      path: "/",
      maxAge: expiresIn,
    });
  }

  return result;
}

// PUT: Update supplier
export async function PUT(
  request: NextRequest,
  context: RouteContext
) {
  try {
    const { id } = await context.params;
    const body = await request.json();

    return await backendFetch(
      request,
      `/suppliers/${id}`,
      "PUT",
      body
    );
  } catch (error) {
    console.error("Supplier PUT error:", error);

    return NextResponse.json(
      { detail: "Unable to update supplier." },
      { status: 502 }
    );
  }
}

// DELETE: Archive supplier
export async function DELETE(
  request: NextRequest,
  context: RouteContext
) {
  try {
    const { id } = await context.params;

    return await backendFetch(
      request,
      `/suppliers/${id}`,
      "DELETE"
    );
  } catch (error) {
    console.error("Supplier DELETE error:", error);

    return NextResponse.json(
      { detail: "Unable to archive supplier." },
      { status: 502 }
    );
  }
}


// GET: Supplier purchase summary
export async function GET(
  request: NextRequest,
  context: RouteContext
) {
  try {
    const { id } = await context.params;

    return await backendFetch(
      request,
      `/suppliers/${id}/purchase-summary`,
      "GET"
    );
  } catch (error) {
    console.error("Supplier summary GET error:", error);

    return NextResponse.json(
      { detail: "Unable to load supplier purchase summary." },
      { status: 502 }
    );
  }
}

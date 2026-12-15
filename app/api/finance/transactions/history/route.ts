
import { NextRequest, NextResponse } from "next/server";

const BACKEND_URL = process.env.BACKEND_API_URL;

async function backendFetch(
  request: NextRequest,
  endpoint: string,
  options?: {
    method?: string;
    body?: string;
  }
)
{
  if (!BACKEND_URL) {
    throw new Error("Backend API URL is not configured.");
  }

  const accessToken = request.cookies.get("np_access_token")?.value;
  const refreshToken = request.cookies.get("np_refresh_token")?.value;

  if (!accessToken && !refreshToken) {
    return {
      response: NextResponse.json(
        { detail: "Please log in again." },
        { status: 401 }
      ),
    };
  }

  async function send(token: string) {
  return fetch(`${BACKEND_URL}/api/v1${endpoint}`, {
    method: options?.method || "GET",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    },
    body: options?.body,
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
      return {
        response: NextResponse.json(
          { detail: "Authentication service is temporarily unavailable." },
          { status: 503 }
        ),
      };
    }
  }

  if (!backendResponse) {
    return {
      response: NextResponse.json(
        { detail: "Session expired. Please log in again." },
        { status: 401 }
      ),
    };
  }

  const result = NextResponse.json(
    await backendResponse.json().catch(() => ({
      detail: "Invalid response from backend.",
    })),
    { status: backendResponse.status }
  );

  if (newAccessToken && expiresIn) {
    result.cookies.set("np_access_token", newAccessToken, {
      httpOnly: true,
      secure: process.env.NODE_ENV === "production",
      sameSite: "lax",
      path: "/",
      maxAge: expiresIn,
    });
  }

  return { response: result };
}

export async function GET(request: NextRequest) {
  try {
    const params = request.nextUrl.searchParams;
    const query = new URLSearchParams();

    const type = params.get("type");
    const search = params.get("search");
    const startDate = params.get("start_date");
    const endDate = params.get("end_date");

    if (type) query.set("type", type);
    if (search) query.set("search", search);
    if (startDate) query.set("start_date", startDate);
    if (endDate) query.set("end_date", endDate);

    const queryString = query.toString();

    const endpoint = `/finance/transactions/history${
      queryString ? `?${queryString}` : ""
    }`;

    const result = await backendFetch(request, endpoint);

    return result.response;
  } catch (error) {
    console.error("Finance transaction history GET error:", error);

    return NextResponse.json(
      { detail: "Unable to load finance transaction history." },
      { status: 502 }
    );
  }
}


export async function POST(request: NextRequest) {
  try {
    const body = await request.json();

    const endpoint = "/finance/transactions";

    const result = await backendFetch(request, endpoint, {
    method: "POST",
    body: JSON.stringify(body),
    });

    return result.response;
  } catch (error) {
    console.error("Finance transaction POST error:", error);

    return NextResponse.json(
      { detail: "Unable to create finance transaction." },
      { status: 502 }
    );
  }
}

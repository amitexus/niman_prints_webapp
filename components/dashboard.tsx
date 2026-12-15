
'use client';

import { useEffect, useMemo, useState } from 'react';
import Link from 'next/link';
import {
  ArrowDownRight,
  ArrowRight,
  ArrowUpRight,
  CalendarDays,
  Clock3,
  Package,
  Search,
  ShoppingBag,
  Wallet,
  TrendingUp,
  RefreshCw,
  AlertTriangle,
  CheckCircle2,
  Info,
  Lightbulb,
  PlusCircle,
  PackagePlus,
  UserRoundPlus,
  ClipboardList,
  Receipt,
} from 'lucide-react';

export interface DashboardData {
  success: boolean;
  period: {
    days: number;
    start_date: string;
    end_date: string;
  };
  financial: {
    currency: string;
    total_income: number;
    total_expenses: number;
    net_cash_flow: number;
    customer_income: number;
    manual_income: number;
    supplier_payments: number;
    manual_expenses: number;
    monthly_summary: {
      month: string;
      income: number;
      expenses: number;
      net_cash_flow: number;
    }[];
  };
  orders: {
    received_in_period: number;
    status_breakdown: Record<string, number>;
    recent: {
      id: string;
      order_number: string;
      customer_name: string;
      product_name: string;
      total_order: number;
      status: string;
      payment_status: string;
      order_date: string | null;
    }[];
  };
  production: {
    pending: number;
    status_breakdown: Record<string, number>;
    priority_jobs: {
      id: string;
      product_name: string;
      quantity: number;
      customer_name: string | null;
      order_number: string | null;
      priority: 'Low' | 'Normal' | 'High' | 'Urgent';
      status: string;
      assigned_to: string | null;
      due_date: string | null;
      attention:
      | 'Overdue'
      | 'Due today'
      | 'Due soon'
      | 'Urgent priority'
      | 'High priority'
      | 'Normal queue';
    }[];
  };
  comparison: {
    previous_period: {
      days: number;
      start_date: string;
      end_date: string;
    };
    financial: {
      total_income: number;
      total_expenses: number;
      net_cash_flow: number;
    };
    orders: {
      received_in_period: number;
    };
  };
}

interface DashboardProps {
  initialData: DashboardData | null;
  loadError: string | null;
}

const formatMoney = (value: number, currency = 'NPR') =>
  new Intl.NumberFormat('en-NP', {
    style: 'currency',
    currency,
    maximumFractionDigits: 0,
  }).format(value || 0);

const formatDate = (value: string | null) => {
  if (!value) return '—';

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return '—';

  return new Intl.DateTimeFormat('en-NP', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    timeZone: 'Asia/Kathmandu',
  }).format(date);
};

const getComparison = (
  current: number,
  previous: number,
  inverse = false
) => {
  if (current === previous) {
    return {
      label: 'No change',
      tone: 'neutral',
      direction: 'same',
    };
  }

  const increased = current > previous;
  const favorable = inverse ? !increased : increased;

  if (previous === 0) {
    return {
      label: current > 0 ? 'New activity' : 'Changed',
      tone: favorable ? 'positive' : 'negative',
      direction: increased ? 'up' : 'down',
    };
  }

  const percentage =
    (Math.abs(current - previous) / Math.abs(previous)) * 100;

  return {
    label: `${increased ? '+' : '-'}${percentage.toFixed(1)}%`,
    tone: favorable ? 'positive' : 'negative',
    direction: increased ? 'up' : 'down',
  };
};

const statusStyles: Record<string, string> = {
  New: 'bg-violet-400/10 text-violet-300',
  'Design Approval': 'bg-blue-400/10 text-blue-300',
  'In Production': 'bg-violet-400/10 text-violet-300',
  'Ready to Ship': 'bg-amber-300/10 text-amber-200',
  Shipped: 'bg-sky-400/10 text-sky-300',
  Delivered: 'bg-emerald-400/10 text-emerald-300',
  Completed: 'bg-emerald-400/10 text-emerald-300',
  Cancelled: 'bg-rose-400/10 text-rose-300',
  Returned: 'bg-rose-400/10 text-rose-300',
};

const orderStatusColors: Record<string, string> = {
  New: 'bg-violet-300',
  'Design Approval': 'bg-blue-400',
  'In Production': 'bg-violet-500',
  'Ready to Ship': 'bg-amber-300',
  Shipped: 'bg-sky-400',
  Delivered: 'bg-emerald-400',
  Completed: 'bg-emerald-300',
  Cancelled: 'bg-rose-400',
  Returned: 'bg-rose-300',
};

export function Dashboard({
  initialData,
  loadError,
}: DashboardProps) {
  const [query, setQuery] = useState('');
  const [data, setData] = useState<DashboardData | null>(initialData);
  const [periodDays, setPeriodDays] = useState(
    initialData?.period.days ?? 30
  );
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [refreshError, setRefreshError] = useState<string | null>(null);

  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  useEffect(() => {
    if (initialData) {
      setLastUpdated(new Date());
    }
  }, [initialData]);

  const handlePeriodChange = async (
    event: React.ChangeEvent<HTMLSelectElement>
  ) => {
    const days = Number(event.target.value);
    const previousDays = periodDays;

    setPeriodDays(days);
    setIsRefreshing(true);
    setRefreshError(null);

    try {
      const response = await fetch(`/api/dashboard?days=${days}`, {
        method: 'GET',
        cache: 'no-store',
      });

      const result = await response.json();

      if (!response.ok || !result.success) {
        throw new Error(
          result.detail || 'Unable to refresh dashboard data.'
        );
      }

      setData(result as DashboardData);
      setLastUpdated(new Date());
    } catch (error) {
      console.error('Dashboard refresh failed:', error);

      setPeriodDays(previousDays);
      setRefreshError(
        error instanceof Error
          ? error.message
          : 'Unable to refresh dashboard data.'
      );
    } finally {
      setIsRefreshing(false);
    }
  };

  const handleManualRefresh = async () => {
    setIsRefreshing(true);
    setRefreshError(null);

    try {
      const response = await fetch(
        `/api/dashboard?days=${periodDays}`,
        {
          method: 'GET',
          cache: 'no-store',
        }
      );

      const result = await response.json();

      if (!response.ok || !result.success) {
        throw new Error(
          result.detail || 'Unable to refresh dashboard data.'
        );
      }

      setData(result as DashboardData);
      setLastUpdated(new Date());
    } catch (error) {
      console.error('Manual dashboard refresh failed:', error);

      setRefreshError(
        error instanceof Error
          ? error.message
          : 'Unable to refresh dashboard data.'
      );
    } finally {
      setIsRefreshing(false);
    }
  };

  const recentOrders = useMemo(() => {
    const orders = data?.orders.recent ?? [];
    const search = query.trim().toLowerCase();

    if (!search) return orders;

    return orders.filter((order) =>
      [
        order.order_number,
        order.customer_name,
        order.product_name,
        order.status,
      ]
        .join(' ')
        .toLowerCase()
        .includes(search)
    );
  }, [data, query]);

  const orderStatuses = Object.entries(
    data?.orders.status_breakdown ?? {}
  ).filter(([, count]) => count > 0);

  const productionStatuses = Object.entries(
    data?.production.status_breakdown ?? {}
  ).filter(([, count]) => count > 0);

  const totalPipelineOrders = orderStatuses.reduce(
    (total, [, count]) => total + count,
    0
  );

  const maxMonthlyValue = Math.max(
    1,
    ...(data?.financial.monthly_summary ?? []).flatMap(
      (month) => [month.income, month.expenses]
    )
  );

  const bestPerformingMonth = useMemo(() => {
    const months = data?.financial.monthly_summary ?? [];

    if (months.length === 0) return null;

    return months.reduce((best, current) =>
      current.net_cash_flow > best.net_cash_flow
        ? current
        : best
    );
  }, [data]);

  const businessAlerts = useMemo(() => {
    if (!data) return [];

    const alerts: {
      type: 'warning' | 'info';
      title: string;
      message: string;
    }[] = [];

    const current = data.financial;
    const previous = data.comparison.financial;

    const currentOrders = data.orders.received_in_period;
    const previousOrders =
      data.comparison.orders.received_in_period;

    // Negative cash flow
    if (current.net_cash_flow < 0) {
      alerts.push({
        type: 'warning',
        title: 'Negative cash flow',
        message:
          'Your cash expenses are higher than cash received during this period.',
      });
    }

    // Cash received declined by 20% or more
    if (
      previous.total_income > 0 &&
      current.total_income <= previous.total_income * 0.8
    ) {
      alerts.push({
        type: 'warning',
        title: 'Cash received is declining',
        message:
          'Cash received has decreased by 20% or more compared with the previous period.',
      });
    }

    // Expenses increased by 20% or more
    if (
      previous.total_expenses > 0 &&
      current.total_expenses >= previous.total_expenses * 1.2
    ) {
      alerts.push({
        type: 'warning',
        title: 'Expenses increased',
        message:
          'Cash expenses have increased by 20% or more compared with the previous period.',
      });
    }

    // Orders declined by 20% or more
    if (
      previousOrders > 0 &&
      currentOrders <= previousOrders * 0.8
    ) {
      alerts.push({
        type: 'info',
        title: 'Order activity decreased',
        message:
          'You received 20% or fewer orders compared with the previous period.',
      });
    }

    // Production workload
    if (data.production.pending >= 10) {
      alerts.push({
        type: 'warning',
        title: 'High production workload',
        message:
          `You currently have ${data.production.pending} active production jobs. Review pending work to avoid delivery delays.`,
      });
    }

    return alerts;
  }, [data]);

  const businessRecommendations = useMemo(() => {
    if (!data) return [];

    const recommendations: {
      priority: 'high' | 'medium' | 'low';
      title: string;
      reason: string;
      action: string;
    }[] = [];

    const current = data.financial;
    const previous = data.comparison.financial;

    const currentOrders = data.orders.received_in_period;
    const previousOrders =
      data.comparison.orders.received_in_period;

    // Negative cash flow
    if (current.net_cash_flow < 0) {
      recommendations.push({
        priority: 'high',
        title: 'Improve cash flow',
        reason:
          'Your cash expenses are higher than the cash received during this period.',
        action:
          'Review manual expenses and supplier payments. Check outstanding customer payments and follow up where necessary.',
      });
    }

    // Cash received decline
    if (
      previous.total_income > 0 &&
      current.total_income <= previous.total_income * 0.8
    ) {
      recommendations.push({
        priority: 'medium',
        title: 'Review customer payments',
        reason:
          'Cash received has declined by at least 20% compared with the previous period.',
        action:
          'Review recent orders and payment records. Follow up with customers who have pending payments.',
      });
    }

    // Order decline
    if (
      previousOrders > 0 &&
      currentOrders <= previousOrders * 0.8
    ) {
      recommendations.push({
        priority: 'medium',
        title: 'Strengthen order generation',
        reason:
          'Order creation has decreased by at least 20% compared with the previous period.',
        action:
          'Review your recent Facebook and Instagram campaigns, product posts, and unanswered customer enquiries.',
      });
    }

    // Expense increase
    if (
      previous.total_expenses > 0 &&
      current.total_expenses >= previous.total_expenses * 1.2
    ) {
      recommendations.push({
        priority: 'medium',
        title: 'Control operating expenses',
        reason:
          'Cash expenses have increased by at least 20% compared with the previous period.',
        action:
          'Review supplier payments and manual expense entries. Identify unnecessary or unusually high spending.',
      });
    }

    // High production workload
    if (data.production.pending >= 10) {
      recommendations.push({
        priority: 'high',
        title: 'Organize production priorities',
        reason:
          `There are currently ${data.production.pending} active production jobs.`,
        action:
          'Review the production queue and prioritize jobs according to promised delivery dates.',
      });
    }

    // No major issues
    if (recommendations.length === 0) {
      recommendations.push({
        priority: 'low',
        title: 'Maintain your current business routine',
        reason:
          'No major performance issues were detected by the current recommendation rules.',
        action:
          'Continue monitoring cash flow, order activity, expenses, and production workload each week.',
      });
    }

    return recommendations;
  }, [data]);

  const lowSalesWarnings = useMemo(() => {
    if (!data) return [];

    const currentOrders = data.orders.received_in_period;
    const previousOrders =
      data.comparison.orders.received_in_period;

    const periodDays = data.period.days;

    const warnings: {
      type: 'warning' | 'info';
      title: string;
      message: string;
    }[] = [];

    // No orders in selected period
    if (currentOrders === 0) {
      warnings.push({
        type: 'warning',
        title: 'No orders received',
        message:
          'No new operational orders were created during the selected period. Review your marketing activity and customer enquiries.',
      });
    } else {
      // Less than one order per week on average
      const expectedMinimum = periodDays / 7;

      if (currentOrders < expectedMinimum) {
        warnings.push({
          type: 'warning',
          title: 'Low order activity',
          message:
            `You received ${currentOrders} orders in ${periodDays} days. Your average is below one order per week.`,
        });
      }
    }

    // Significant decline compared with previous period
    if (
      previousOrders > 0 &&
      currentOrders <= previousOrders * 0.8
    ) {
      warnings.push({
        type: 'info',
        title: 'Order volume has declined',
        message:
          `Orders decreased from ${previousOrders} to ${currentOrders} compared with the previous period.`,
      });
    }

    return warnings;
  }, [data]);

  const currency = data?.financial.currency ?? 'NPR';

  const metrics = [
    {
      label: 'Cash received',
      value: formatMoney(data?.financial.total_income ?? 0, currency),
      note: 'Customer payments + manual income',
      icon: Wallet,
      color: 'text-violet-300',
    },
    {
      label: 'Orders received',
      value: String(data?.orders.received_in_period ?? 0),
      note: 'Orders created in selected period',
      icon: ShoppingBag,
      color: 'text-blue-300',
    },
    {
      label: 'Net cash flow',
      value: formatMoney(data?.financial.net_cash_flow ?? 0, currency),
      note: 'Cash received minus cash expenses',
      icon: TrendingUp,
      color: 'text-emerald-300',
    },
    {
      label: 'Pending production',
      value: String(data?.production.pending ?? 0),
      note: 'Active production jobs',
      icon: Clock3,
      color: 'text-amber-300',
    },
  ];

  return (
    <main className="min-w-0 flex-1">
      <header className="sticky top-0 z-20 flex min-h-[76px] items-center justify-between gap-3 border-b border-line bg-[#090b12]/90 px-4 backdrop-blur-xl sm:px-5 md:px-8">
        <div className="min-w-0">
          <div className="flex items-center gap-2 text-[10px] text-slate-500">
            <span>Workspace</span>
            <span className="text-slate-700">/</span>
            <span className="text-slate-300">Overview</span>
          </div>
          <h1 className="mt-1 text-base font-semibold tracking-tight text-white sm:text-[17px]">
            Business overview <span className="text-violet-300">✦</span>
          </h1>
        </div>

        <div className="flex shrink-0 items-center gap-2">
          <div className="flex items-center gap-2 rounded-xl border border-line bg-panel px-3 py-2">
            <CalendarDays size={14} className="text-violet-300" />

            <select
              value={periodDays}
              onChange={handlePeriodChange}
              disabled={isRefreshing}
              className="max-w-[110px] bg-transparent text-[10px] text-slate-300 outline-none disabled:cursor-wait"
            >
              <option value={7} className="bg-[#11141f]">
                Last 7 days
              </option>
              <option value={30} className="bg-[#11141f]">
                Last 30 days
              </option>
              <option value={90} className="bg-[#11141f]">
                Last 90 days
              </option>
              <option value={365} className="bg-[#11141f]">
                Last 365 days
              </option>
            </select>
          </div>

          <button
            type="button"
            onClick={handleManualRefresh}
            disabled={isRefreshing}
            title="Refresh dashboard"
            aria-label="Refresh dashboard"
            className="rounded-xl border border-line bg-panel p-2.5 text-slate-400 transition hover:border-violet-400/40 hover:text-violet-300 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <RefreshCw
              size={15}
              className={isRefreshing ? 'animate-spin' : ''}
            />
          </button>
        </div>
      </header>

      <div className="mx-auto max-w-[1500px] space-y-5 p-4 sm:p-5 md:space-y-6 md:p-8">
        <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
          <div>
            <div className="flex items-center gap-2">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
              <span className="text-[10px] font-semibold uppercase tracking-[.15em] text-emerald-300">
                Live business data
              </span>
            </div>
            <h2 className="mt-2 text-2xl font-semibold tracking-tight text-white">
              Dashboard overview
            </h2>
            <p className="mt-1 text-xs text-slate-500">
              Your business performance for the selected period.
            </p>

            {data && (
              <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1.5">
                <p className="flex items-center gap-1.5 text-[10px] text-violet-300">
                  <CalendarDays size={12} />
                  <span>
                    {formatDate(data.period.start_date)}
                    {' – '}
                    {formatDate(data.period.end_date)}
                  </span>
                </p>

                {lastUpdated && (
                  <p className="flex items-center gap-1.5 text-[10px] text-slate-500">
                    <Clock3 size={11} />
                    Last updated: {new Intl.DateTimeFormat('en-NP', {
                      hour: '2-digit',
                      minute: '2-digit',
                      timeZone: 'Asia/Kathmandu',
                    }).format(lastUpdated)}
                  </p>
                )}
              </div>
            )}
          </div>
        </div>


        {loadError && (
          <div className="rounded-xl border border-rose-400/20 bg-rose-400/[.06] px-4 py-3">
            <p className="text-xs font-semibold text-rose-300">
              Dashboard data unavailable
            </p>
            <p className="mt-1 text-[11px] text-rose-200/70">
              {loadError}
            </p>
          </div>
        )}
        {refreshError && (
          <div className="rounded-xl border border-rose-400/20 bg-rose-400/[.06] px-4 py-3">
            <p className="text-xs font-semibold text-rose-300">
              Dashboard refresh failed
            </p>
            <p className="mt-1 text-[11px] text-rose-200/70">
              {refreshError}
            </p>
          </div>
        )}

        {!data && !loadError && (
          <div className="rounded-xl border border-line bg-panel p-5 text-sm text-slate-400">
            No dashboard data is available yet.
          </div>
        )}

        {data && (
          <>
            <section className="rounded-2xl border border-line bg-panel p-4 sm:p-5">
              <div className="mb-4">
                <h3 className="text-[13px] font-semibold text-white">
                  Quick actions
                </h3>
                <p className="mt-1 text-[10px] text-slate-500">
                  Quickly access your everyday business operations.
                </p>
              </div>

              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 xl:grid-cols-5">
                {[
                  {
                    label: 'Create Order',
                    description: 'Register a new order',
                    href: '/orders?action=create',
                    icon: PlusCircle,
                    color: 'text-violet-300',
                    bg: 'bg-violet-400/10',
                  },
                  {
                    label: 'Add Product',
                    description: 'Add to your catalog',
                    href: '/products?action=create',
                    icon: PackagePlus,
                    color: 'text-blue-300',
                    bg: 'bg-blue-400/10',
                  },
                  {
                    label: 'Add Customer',
                    description: 'Save customer details',
                    href: '/customers?action=create',
                    icon: UserRoundPlus,
                    color: 'text-emerald-300',
                    bg: 'bg-emerald-400/10',
                  },
                  {
                    label: 'New Production Job',
                    description: 'Start a production job',
                    href: '/production?action=create',
                    icon: ClipboardList,
                    color: 'text-amber-300',
                    bg: 'bg-amber-400/10',
                  },
                  {
                    label: 'Record Transaction',
                    description: 'Add income or expense',
                    href: '/finance?action=create',
                    icon: Receipt,
                    color: 'text-cyan-300',
                    bg: 'bg-cyan-400/10',
                  },
                ].map((action) => {
                  const Icon = action.icon;

                  return (
                    <Link
                      key={action.label}
                      href={action.href}
                      className="group rounded-xl border border-line bg-white/[.02] p-3 transition hover:border-violet-400/30 hover:bg-violet-400/[.045]"
                    >
                      <div className={`mb-3 grid h-9 w-9 place-items-center rounded-xl ${action.bg} ${action.color}`}>
                        <Icon size={17} />
                      </div>

                      <p className="text-[10px] font-semibold text-slate-200 transition group-hover:text-white">
                        {action.label}
                      </p>

                      <p className="mt-1 text-[9px] leading-relaxed text-slate-500">
                        {action.description}
                      </p>

                      <div className="mt-3 flex items-center gap-1 text-[9px] font-medium text-violet-300">
                        Open <ArrowRight size={11} />
                      </div>
                    </Link>
                  );
                })}
              </div>
            </section>
            <section className="space-y-3">
              <div>
                <h3 className="text-[13px] font-semibold text-white">
                  Period comparison
                </h3>
                <p className="mt-1 text-[10px] text-slate-500">
                  Compared with{' '}
                  {formatDate(data.comparison.previous_period.start_date)}
                  {' – '}
                  {formatDate(data.comparison.previous_period.end_date)}
                </p>
              </div>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
                {[
                  {
                    label: 'Cash received',
                    current: data.financial.total_income,
                    previous: data.comparison.financial.total_income,
                    inverse: false,
                    money: true,
                  },
                  {
                    label: 'Expenses',
                    current: data.financial.total_expenses,
                    previous: data.comparison.financial.total_expenses,
                    inverse: true,
                    money: true,
                  },
                  {
                    label: 'Net cash flow',
                    current: data.financial.net_cash_flow,
                    previous: data.comparison.financial.net_cash_flow,
                    inverse: false,
                    money: true,
                  },
                  {
                    label: 'Orders received',
                    current: data.orders.received_in_period,
                    previous: data.comparison.orders.received_in_period,
                    inverse: false,
                    money: false,
                  },
                ].map((item) => {
                  const comparison = getComparison(
                    item.current,
                    item.previous,
                    item.inverse
                  );

                  const comparisonColor =
                    comparison.tone === 'positive'
                      ? 'text-emerald-300'
                      : comparison.tone === 'negative'
                        ? 'text-rose-300'
                        : 'text-slate-400';

                  const DirectionIcon =
                    comparison.direction === 'up'
                      ? ArrowUpRight
                      : comparison.direction === 'down'
                        ? ArrowDownRight
                        : ArrowRight;

                  return (
                    <div
                      key={item.label}
                      className="rounded-2xl border border-line bg-panel p-4"
                    >
                      <p className="text-[10px] font-medium text-slate-400">
                        {item.label}
                      </p>

                      <p className="mt-3 break-words text-lg font-semibold text-white">
                        {item.money
                          ? formatMoney(item.current, currency)
                          : item.current}
                      </p>

                      <div className={`mt-2 flex items-center gap-1.5 text-[10px] font-medium ${comparisonColor}`}>
                        <DirectionIcon size={13} />
                        <span>{comparison.label}</span>
                        <span className="font-normal text-slate-500">
                          vs previous period
                        </span>
                      </div>

                      <p className="mt-1 text-[9px] text-slate-600">
                        Previous:{' '}
                        {item.money
                          ? formatMoney(item.previous, currency)
                          : item.previous}
                      </p>
                    </div>
                  );
                })}
              </div>
            </section>
            <section className="rounded-2xl border border-line bg-panel p-5 sm:p-6">
              <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="rounded-lg bg-emerald-400/10 p-2 text-emerald-300">
                      <TrendingUp size={17} />
                    </span>
                    <span className="text-[10px] font-semibold uppercase tracking-wider text-emerald-300">
                      Monthly performance
                    </span>
                  </div>

                  <h3 className="mt-3 text-[15px] font-semibold text-white">
                    Best-performing month
                  </h3>

                  <p className="mt-1 text-[10px] text-slate-500">
                    Highest net cash flow in the selected period
                  </p>
                </div>

                {bestPerformingMonth ? (
                  <div className="sm:text-right">
                    <p className="text-[11px] font-medium text-slate-400">
                      {bestPerformingMonth.month}
                    </p>

                    <p className={`mt-1 text-2xl font-semibold ${bestPerformingMonth.net_cash_flow >= 0
                      ? 'text-emerald-300'
                      : 'text-rose-300'
                      }`}>
                      {formatMoney(
                        bestPerformingMonth.net_cash_flow,
                        currency
                      )}
                    </p>

                    <p className="mt-1 text-[9px] text-slate-500">
                      Net cash flow
                    </p>
                  </div>
                ) : (
                  <p className="text-xs text-slate-500">
                    No monthly financial data available.
                  </p>
                )}
              </div>

              {bestPerformingMonth && (
                <div className="mt-5 grid grid-cols-2 gap-3 border-t border-line pt-4">
                  <div>
                    <p className="text-[10px] text-slate-500">
                      Cash received
                    </p>
                    <p className="mt-1 text-sm font-semibold text-white">
                      {formatMoney(bestPerformingMonth.income, currency)}
                    </p>
                  </div>

                  <div>
                    <p className="text-[10px] text-slate-500">
                      Cash expenses
                    </p>
                    <p className="mt-1 text-sm font-semibold text-white">
                      {formatMoney(bestPerformingMonth.expenses, currency)}
                    </p>
                  </div>
                </div>
              )}
            </section>

            <section className="rounded-2xl border border-line bg-panel p-4 sm:p-5">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <h3 className="text-[13px] font-semibold text-white">
                    Business alerts
                  </h3>
                  <p className="mt-1 text-[10px] text-slate-500">
                    Important updates based on your business performance
                  </p>
                </div>

                <span className="rounded-lg bg-white/[.04] px-2.5 py-1 text-[10px] text-slate-400">
                  {businessAlerts.length} alerts
                </span>
              </div>

              {businessAlerts.length > 0 ? (
                <div className="mt-4 space-y-3">
                  {businessAlerts.map((alert, index) => {
                    const isWarning = alert.type === 'warning';

                    return (
                      <div
                        key={`${alert.title}-${index}`}
                        className={`flex items-start gap-3 rounded-xl border p-3 ${isWarning
                          ? 'border-amber-400/15 bg-amber-400/[.045]'
                          : 'border-blue-400/15 bg-blue-400/[.045]'
                          }`}
                      >
                        <span
                          className={`mt-0.5 rounded-lg p-2 ${isWarning
                            ? 'bg-amber-400/10 text-amber-300'
                            : 'bg-blue-400/10 text-blue-300'
                            }`}
                        >
                          {isWarning ? (
                            <AlertTriangle size={15} />
                          ) : (
                            <Info size={15} />
                          )}
                        </span>

                        <div className="min-w-0">
                          <p
                            className={`text-[11px] font-semibold ${isWarning
                              ? 'text-amber-200'
                              : 'text-blue-200'
                              }`}
                          >
                            {alert.title}
                          </p>

                          <p className="mt-1 text-[10px] leading-relaxed text-slate-400">
                            {alert.message}
                          </p>
                        </div>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <div className="mt-4 flex items-center gap-3 rounded-xl border border-emerald-400/15 bg-emerald-400/[.045] p-4">
                  <span className="rounded-lg bg-emerald-400/10 p-2 text-emerald-300">
                    <CheckCircle2 size={17} />
                  </span>

                  <div>
                    <p className="text-[11px] font-semibold text-emerald-200">
                      No major business alerts
                    </p>
                    <p className="mt-1 text-[10px] text-slate-400">
                      No significant issues were detected in the selected period.
                    </p>
                  </div>
                </div>
              )}
            </section>

            <section className="rounded-2xl border border-line bg-panel p-4 sm:p-5">
              <div className="flex items-center gap-3">
                <span className="rounded-xl bg-violet-400/10 p-2.5 text-violet-300">
                  <Lightbulb size={18} />
                </span>

                <div>
                  <h3 className="text-[13px] font-semibold text-white">
                    Smart business recommendations
                  </h3>
                  <p className="mt-1 text-[10px] text-slate-500">
                    Suggested actions based on your business performance
                  </p>
                </div>
              </div>

              <div className="mt-4 space-y-3">
                {businessRecommendations.map((item, index) => (
                  <div
                    key={`${item.title}-${index}`}
                    className="rounded-xl border border-line bg-white/[.02] p-3 sm:p-4"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h4 className="text-[11px] font-semibold text-white">
                        {item.title}
                      </h4>

                      <span
                        className={`rounded-md px-2 py-1 text-[9px] font-semibold uppercase ${item.priority === 'high'
                          ? 'bg-rose-400/10 text-rose-300'
                          : item.priority === 'medium'
                            ? 'bg-amber-400/10 text-amber-300'
                            : 'bg-emerald-400/10 text-emerald-300'
                          }`}
                      >
                        {item.priority} priority
                      </span>
                    </div>

                    <p className="mt-2 text-[10px] leading-relaxed text-slate-400">
                      {item.reason}
                    </p>

                    <div className="mt-3 rounded-lg bg-violet-400/[.06] p-3">
                      <p className="flex items-center gap-1.5 text-[9px] font-semibold uppercase tracking-wider text-violet-300">
                        <ArrowRight size={11} />
                        Recommended action
                      </p>

                      <p className="mt-1.5 text-[10px] leading-relaxed text-slate-300">
                        {item.action}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </section>

            <section className="rounded-2xl border border-line bg-panel p-4 sm:p-5">
              <div className="flex items-center gap-3">
                <span className="rounded-xl bg-amber-400/10 p-2.5 text-amber-300">
                  <ShoppingBag size={18} />
                </span>

                <div>
                  <h3 className="text-[13px] font-semibold text-white">
                    Sales activity monitor
                  </h3>
                  <p className="mt-1 text-[10px] text-slate-500">
                    Order activity and low-sales detection
                  </p>
                </div>
              </div>

              <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl bg-white/[.025] p-3">
                <div>
                  <p className="text-[10px] text-slate-500">
                    Orders in selected period
                  </p>
                  <p className="mt-1 text-xl font-semibold text-white">
                    {data.orders.received_in_period}
                  </p>
                </div>

                <div className="text-right">
                  <p className="text-[10px] text-slate-500">
                    Period
                  </p>
                  <p className="mt-1 text-sm font-medium text-slate-300">
                    {data.period.days} days
                  </p>
                </div>
              </div>

              {lowSalesWarnings.length > 0 ? (
                <div className="mt-4 space-y-3">
                  {lowSalesWarnings.map((warning, index) => (
                    <div
                      key={`${warning.title}-${index}`}
                      className={`flex items-start gap-3 rounded-xl border p-3 ${warning.type === 'warning'
                        ? 'border-amber-400/15 bg-amber-400/[.045]'
                        : 'border-blue-400/15 bg-blue-400/[.045]'
                        }`}
                    >
                      <span
                        className={`mt-0.5 rounded-lg p-2 ${warning.type === 'warning'
                          ? 'bg-amber-400/10 text-amber-300'
                          : 'bg-blue-400/10 text-blue-300'
                          }`}
                      >
                        {warning.type === 'warning' ? (
                          <AlertTriangle size={15} />
                        ) : (
                          <Info size={15} />
                        )}
                      </span>

                      <div>
                        <p className="text-[11px] font-semibold text-white">
                          {warning.title}
                        </p>
                        <p className="mt-1 text-[10px] leading-relaxed text-slate-400">
                          {warning.message}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="mt-4 flex items-center gap-3 rounded-xl border border-emerald-400/15 bg-emerald-400/[.045] p-3">
                  <CheckCircle2 size={17} className="text-emerald-300" />
                  <p className="text-[10px] text-emerald-200">
                    No low-sales warnings detected for this period.
                  </p>
                </div>
              )}
            </section>

            <section className="rounded-2xl border border-line bg-panel p-4 sm:p-5">
              <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
                <div className="flex items-center gap-3">
                  <span className="rounded-xl bg-amber-400/10 p-2.5 text-amber-300">
                    <Package size={18} />
                  </span>

                  <div>
                    <h3 className="text-[13px] font-semibold text-white">
                      Production priority
                    </h3>
                    <p className="mt-1 text-[10px] text-slate-500">
                      Jobs requiring attention first
                    </p>
                  </div>
                </div>

                <span className="rounded-lg bg-white/[.04] px-3 py-1.5 text-[10px] text-slate-400">
                  {data.production.pending} active jobs
                </span>
              </div>

              {data.production.priority_jobs.length > 0 ? (
                <div className="mt-4 space-y-3">
                  {data.production.priority_jobs.map((job) => {
                    const attentionStyles: Record<string, string> = {
                      Overdue: 'bg-rose-400/10 text-rose-300 border-rose-400/20',
                      'Due today': 'bg-amber-400/10 text-amber-300 border-amber-400/20',
                      'Due soon': 'bg-blue-400/10 text-blue-300 border-blue-400/20',
                      'Urgent priority': 'bg-rose-400/10 text-rose-300 border-rose-400/20',
                      'High priority': 'bg-orange-400/10 text-orange-300 border-orange-400/20',
                      'Normal queue': 'bg-slate-400/10 text-slate-300 border-slate-400/20',
                    };

                    const priorityStyles: Record<string, string> = {
                      Urgent: 'text-rose-300',
                      High: 'text-orange-300',
                      Normal: 'text-slate-300',
                      Low: 'text-slate-500',
                    };

                    return (
                      <div
                        key={job.id}
                        className="rounded-xl border border-line bg-white/[.02] p-3 sm:p-4"
                      >
                        <div className="flex flex-wrap items-start justify-between gap-2">
                          <div className="min-w-0">
                            <h4 className="break-words text-[11px] font-semibold text-white">
                              {job.product_name}
                            </h4>

                            <p className="mt-1 text-[10px] text-slate-400">
                              {job.customer_name || 'Customer not specified'}
                            </p>

                            {job.order_number && (
                              <p className="mt-1 break-all text-[9px] text-violet-300">
                                {job.order_number}
                              </p>
                            )}
                          </div>

                          <span
                            className={`rounded-md border px-2 py-1 text-[9px] font-semibold ${attentionStyles[job.attention] ??
                              attentionStyles['Normal queue']
                              }`}
                          >
                            {job.attention}
                          </span>
                        </div>

                        <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-line pt-3">
                          <span className="text-[9px] text-slate-400">
                            Qty: <strong className="text-slate-200">{job.quantity}</strong>
                          </span>

                          <span className={`text-[9px] font-semibold ${priorityStyles[job.priority] ?? 'text-slate-300'}`}>
                            {job.priority} priority
                          </span>

                          <span className="text-[9px] text-slate-400">
                            {job.status}
                          </span>
                        </div>

                        <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
                          <span className="flex items-center gap-1.5 text-[9px] text-slate-500">
                            <Clock3 size={11} />
                            {job.due_date
                              ? `Due: ${formatDate(job.due_date)}`
                              : 'No deadline set'}
                          </span>

                          <span className="text-[9px] text-slate-500">
                            Assigned: {job.assigned_to || 'Unassigned'}
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <div className="mt-4 rounded-xl border border-emerald-400/15 bg-emerald-400/[.045] p-4 text-center">
                  <CheckCircle2 size={18} className="mx-auto text-emerald-300" />
                  <p className="mt-2 text-[11px] font-semibold text-emerald-200">
                    No active production jobs
                  </p>
                  <p className="mt-1 text-[10px] text-slate-500">
                    Your production queue is currently clear.
                  </p>
                </div>
              )}

              {data.production.priority_jobs.length > 0 && (
                <p className="mt-4 border-t border-line pt-3 text-[9px] text-slate-600">
                  Showing the 10 highest-priority active jobs. Review the Production page for the complete queue.
                </p>
              )}
            </section>

            <section className="grid min-w-0 gap-4 xl:grid-cols-[1.65fr_1fr]">
              <div className="min-w-0 rounded-2xl border border-line bg-panel p-4 sm:p-5">
                <div>
                  <h3 className="text-[13px] font-semibold text-white">
                    Cash flow overview
                  </h3>
                  <p className="mt-1 text-[10px] text-slate-500">
                    Monthly income and expenses
                  </p>
                </div>

                <div className="mt-5 grid grid-cols-2 gap-3">
                  <div className="rounded-xl bg-white/[.025] p-3">
                    <p className="text-[10px] text-slate-500">
                      Total income
                    </p>
                    <p className="mt-1 break-words text-base font-semibold text-white">
                      {formatMoney(data.financial.total_income, currency)}
                    </p>
                  </div>
                  <div className="rounded-xl bg-white/[.025] p-3">
                    <p className="text-[10px] text-slate-500">
                      Total expenses
                    </p>
                    <p className="mt-1 break-words text-base font-semibold text-white">
                      {formatMoney(data.financial.total_expenses, currency)}
                    </p>
                  </div>
                </div>

                <div className="mt-6 space-y-5">
                  {data.financial.monthly_summary.length === 0 && (
                    <p className="py-8 text-center text-xs text-slate-500">
                      No monthly financial records found.
                    </p>
                  )}

                  {data.financial.monthly_summary.map((month) => (
                    <div key={month.month}>
                      <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                        <span className="text-[11px] font-medium text-slate-300">
                          {month.month}
                        </span>
                        <span className="text-[10px] text-slate-500">
                          Net cash flow:{' '}
                          {formatMoney(month.net_cash_flow, currency)}
                        </span>
                      </div>

                      <div className="space-y-2">
                        <div className="flex items-center gap-2">
                          <span className="w-16 shrink-0 text-[9px] text-slate-500">
                            Income
                          </span>
                          <div className="h-2 min-w-0 flex-1 overflow-hidden rounded-full bg-white/[.05]">
                            <div
                              className="h-full rounded-full bg-violet-400"
                              style={{
                                width: `${(month.income / maxMonthlyValue) * 100}%`,
                              }}
                            />
                          </div>
                          <span className="w-20 shrink-0 text-right text-[9px] text-slate-400">
                            {formatMoney(month.income, currency)}
                          </span>
                        </div>

                        <div className="flex items-center gap-2">
                          <span className="w-16 shrink-0 text-[9px] text-slate-500">
                            Expenses
                          </span>
                          <div className="h-2 min-w-0 flex-1 overflow-hidden rounded-full bg-white/[.05]">
                            <div
                              className="h-full rounded-full bg-rose-400/80"
                              style={{
                                width: `${(month.expenses / maxMonthlyValue) * 100}%`,
                              }}
                            />
                          </div>
                          <span className="w-20 shrink-0 text-right text-[9px] text-slate-400">
                            {formatMoney(month.expenses, currency)}
                          </span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>

                <div className="mt-5 flex flex-wrap gap-4 border-t border-line pt-4">
                  <span className="flex items-center gap-2 text-[10px] text-slate-400">
                    <i className="h-2 w-2 rounded-full bg-violet-400" />
                    Income
                  </span>
                  <span className="flex items-center gap-2 text-[10px] text-slate-400">
                    <i className="h-2 w-2 rounded-full bg-rose-400" />
                    Expenses
                  </span>
                </div>
              </div>

              <div className="min-w-0 rounded-2xl border border-line bg-panel p-4 sm:p-5">
                <div>
                  <h3 className="text-[13px] font-semibold text-white">
                    Order status
                  </h3>
                  <p className="mt-1 text-[10px] text-slate-500">
                    Current order pipeline · All time
                  </p>
                </div>

                <div className="mt-6 flex items-center gap-4">
                  <div className="grid h-24 w-24 shrink-0 place-items-center rounded-full border-[8px] border-violet-400/30">
                    <div className="text-center">
                      <p className="text-2xl font-semibold text-white">
                        {totalPipelineOrders}
                      </p>
                      <p className="text-[9px] text-slate-500">Orders</p>
                    </div>
                  </div>

                  <div className="min-w-0 flex-1 space-y-2.5">
                    {orderStatuses.slice(0, 5).map(([status, count]) => (
                      <div
                        key={status}
                        className="flex items-center justify-between gap-2 text-[10px]"
                      >
                        <span className="flex min-w-0 items-center gap-2 text-slate-400">
                          <i
                            className={`h-1.5 w-1.5 shrink-0 rounded-full ${orderStatusColors[status] ?? 'bg-slate-500'
                              }`}
                          />
                          <span className="truncate">{status}</span>
                        </span>
                        <span className="font-medium text-slate-300">
                          {count}
                        </span>
                      </div>
                    ))}

                    {orderStatuses.length === 0 && (
                      <p className="text-[10px] text-slate-500">
                        No orders found.
                      </p>
                    )}
                  </div>
                </div>

                <p className="mt-5 border-t border-line pt-3 text-[10px] text-slate-600">
                  Status counts show the current state of all operational orders.
                </p>
              </div>
            </section>

            <section className="grid min-w-0 gap-4 xl:grid-cols-[1.65fr_1fr]">
              <div className="min-w-0 overflow-hidden rounded-2xl border border-line bg-panel">
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-4 py-4 sm:px-5">
                  <div>
                    <h3 className="text-[13px] font-semibold text-white">
                      Recent orders
                    </h3>
                    <p className="mt-1 text-[10px] text-slate-500">
                      Latest customer orders
                    </p>
                  </div>
                  <span className="text-[10px] text-violet-300">
                    {data.orders.recent.length} shown
                  </span>
                </div>

                <div className="border-b border-line px-4 py-3 sm:px-5">
                  <div className="flex items-center gap-2 rounded-lg border border-line bg-[#0b0e16] px-3 py-2">
                    <Search size={13} className="shrink-0 text-slate-500" />
                    <input
                      value={query}
                      onChange={(event) => setQuery(event.target.value)}
                      placeholder="Search orders or customers..."
                      className="w-full min-w-0 bg-transparent text-[11px] text-white outline-none placeholder:text-slate-600"
                    />
                  </div>
                </div>

                <div className="hidden overflow-x-auto lg:block">
                  <table className="w-full min-w-[600px] text-left">
                    <thead>
                      <tr className="text-[9px] uppercase tracking-wider text-slate-600">
                        <th className="px-5 py-3 font-semibold">Order</th>
                        <th className="px-3 py-3 font-semibold">Customer</th>
                        <th className="px-3 py-3 font-semibold">Amount</th>
                        <th className="px-5 py-3 font-semibold">Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {recentOrders.map((order) => (
                        <tr
                          key={order.id}
                          className="border-t border-line/70 text-[10px] hover:bg-white/[.018]"
                        >
                          <td className="px-5 py-3.5 font-semibold text-violet-300">
                            {order.order_number}
                            <p className="mt-1 text-[9px] font-normal text-slate-600">
                              {formatDate(order.order_date)}
                            </p>
                          </td>
                          <td className="px-3 py-3.5 text-slate-300">
                            <p>{order.customer_name}</p>
                            <p className="mt-1 max-w-[160px] truncate text-[9px] text-slate-500">
                              {order.product_name}
                            </p>
                          </td>
                          <td className="whitespace-nowrap px-3 py-3.5 font-medium text-slate-200">
                            {formatMoney(order.total_order, currency)}
                          </td>
                          <td className="whitespace-nowrap px-5 py-3.5">
                            <span
                              className={`rounded-md px-2 py-1 text-[9px] ${statusStyles[order.status] ??
                                'bg-slate-400/10 text-slate-300'
                                }`}
                            >
                              {order.status}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="divide-y divide-line lg:hidden">
                  {recentOrders.map((order) => (
                    <div key={order.id} className="space-y-2 px-4 py-3.5">
                      <div className="flex items-start justify-between gap-3">
                        <div className="min-w-0">
                          <p className="break-all text-[10px] font-semibold text-violet-300">
                            {order.order_number}
                          </p>
                          <p className="mt-1 truncate text-[11px] text-slate-200">
                            {order.customer_name}
                          </p>
                          <p className="mt-1 truncate text-[10px] text-slate-500">
                            {order.product_name}
                          </p>
                        </div>
                        <p className="shrink-0 text-[11px] font-semibold text-white">
                          {formatMoney(order.total_order, currency)}
                        </p>
                      </div>
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span
                          className={`rounded-md px-2 py-1 text-[9px] ${statusStyles[order.status] ??
                            'bg-slate-400/10 text-slate-300'
                            }`}
                        >
                          {order.status}
                        </span>
                        <span className="text-[9px] text-slate-600">
                          {formatDate(order.order_date)}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>

                {recentOrders.length === 0 && (
                  <p className="px-5 py-8 text-center text-[11px] text-slate-500">
                    No matching orders found.
                  </p>
                )}
              </div>

              <div className="min-w-0 rounded-2xl border border-line bg-panel p-4 sm:p-5">
                <div>
                  <h3 className="text-[13px] font-semibold text-white">
                    Production overview
                  </h3>
                  <p className="mt-1 text-[10px] text-slate-500">
                    Current production workload
                  </p>
                </div>

                <div className="mt-5 flex items-center gap-3 rounded-xl bg-white/[.025] p-3">
                  <div className="rounded-lg bg-amber-300/10 p-2.5 text-amber-300">
                    <Package size={18} />
                  </div>
                  <div>
                    <p className="text-xl font-semibold text-white">
                      {data.production.pending}
                    </p>
                    <p className="text-[10px] text-slate-500">
                      Active production jobs
                    </p>
                  </div>
                </div>

                <div className="mt-5 space-y-3">
                  {productionStatuses.map(([status, count]) => (
                    <div
                      key={status}
                      className="flex items-center justify-between gap-3 text-[10px]"
                    >
                      <span className="min-w-0 truncate text-slate-400">
                        {status}
                      </span>
                      <span className="font-medium text-slate-200">
                        {count}
                      </span>
                    </div>
                  ))}

                  {productionStatuses.length === 0 && (
                    <p className="text-[10px] text-slate-500">
                      No production jobs found.
                    </p>
                  )}
                </div>
              </div>
            </section>

            <section className="relative overflow-hidden rounded-2xl border border-violet-400/20 bg-gradient-to-r from-violet-500/[.13] via-indigo-500/[.08] to-transparent p-5 md:p-6">
              <div className="pointer-events-none absolute -right-8 -top-16 h-48 w-48 rounded-full bg-violet-500/10 blur-3xl" />
              <div className="relative flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                <div className="flex gap-3">
                  <div className="grid h-10 w-10 shrink-0 place-items-center rounded-xl border border-violet-300/20 bg-violet-400/10 text-violet-200">
                    <TrendingUp size={19} />
                  </div>
                  <div>
                    <h3 className="text-[13px] font-semibold text-white">
                      Business performance at a glance
                    </h3>
                    <p className="mt-1 max-w-xl text-[10px] leading-relaxed text-slate-400">
                      Review cash received, expenses, order activity and
                      production workload from your live business records.
                    </p>
                  </div>
                </div>
                <div className="flex shrink-0 items-center gap-2 text-[10px] text-emerald-300">
                  <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                  Connected dashboard data
                </div>
              </div>
            </section>
          </>
        )}

        <footer className="flex flex-col items-center justify-between gap-2 pb-4 text-center text-[9px] text-slate-500 sm:flex-row sm:items-center sm:text-left">
          <span>© 2026 Niman Prints. Business OS v1.0.0</span>
        </footer>
      </div>
    </main>
  );
}


export type FinanceCategory =
  | 'Sales'
  | 'Product Cost'
  | 'Advertising'
  | 'Packaging'
  | 'Delivery'
  | 'Salary'
  | 'Rent'
  | 'Utilities'
  | 'Equipment'
  | 'EMI'
  | 'Other'
  | 'Supplier Payments (Inventory)';

export type FinanceTransactionType = 'Income' | 'Expense';

export type FinancePaymentMethod =
  | 'Cash'
  | 'Bank'
  | 'Bank Transfer'
  | 'eSewa'
  | 'Khalti'
  | 'Online'
  | 'COD'
  | 'Other';

export type FinanceTransactionSource =
  | 'manual'
  | 'customer_payment'
  | 'supplier_payment';

export type FinanceTransaction = {
  id: string;
  date: string;
  description: string;
  type: FinanceTransactionType;
  category: FinanceCategory;
  amount: number;
  currency: 'NPR' | 'INR';
  exchangeRate: number;
  paymentMethod: FinancePaymentMethod;
  reference: string;
  notes: string;
  source: FinanceTransactionSource;
  canDelete: boolean;
};

export type FinanceTransactionApi = {
  id: string;
  date: string;
  description: string;
  type: FinanceTransactionType;
  category: string;
  amount: number;
  currency: 'NPR' | 'INR';
  exchangeRate: number;
  paymentMethod: string;
  reference?: string;
  notes?: string;
  source: FinanceTransactionSource;
  canDelete: boolean;
};

export function mapFinanceTransaction(
  item: FinanceTransactionApi,
): FinanceTransaction {
  return {
    id: item.id,
    date: item.date,
    description: item.description,
    type: item.type,
    category: item.category as FinanceCategory,
    amount: item.amount,
    currency: item.currency,
    exchangeRate: item.exchangeRate,
    paymentMethod: item.paymentMethod as FinancePaymentMethod,
    reference: item.reference ?? '',
    notes: item.notes ?? '',
    source: item.source,
    canDelete: item.canDelete,
  };
}

export type FinancialTarget = {
  monthlyRevenueTarget: number;
  monthlyProfitTarget: number;
  currency: 'NPR';
};

export const initialFinancialTargets: FinancialTarget = {
  monthlyRevenueTarget: 150000,
  monthlyProfitTarget: 50000,
  currency: 'NPR',
};

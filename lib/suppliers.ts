
export type SupplierCountry = 'Nepal' | 'India';

export type Supplier = {
  id: string;
  name: string;
  contactPerson: string;
  phone: string;
  email: string;
  address: string;
  country: SupplierCountry;
  currency: 'NPR' | 'INR';
  category: string;
  openingBalance: number;
  panVat: string;
  notes: string;
  isActive: boolean;
  createdAt?: string;
  updatedAt?: string;
};

export type SupplierApiResponse = {
  id: string;
  business_id: string;
  name: string;
  contact_person: string;
  phone: string;
  email: string | null;
  address: string;
  country?: SupplierCountry;
  currency?: 'NPR' | 'INR';
  category?: string;
  opening_balance?: number;
  pan_vat?: string;
  notes: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
};

export function mapSupplierFromApi(
  supplier: SupplierApiResponse
): Supplier {
  return {
    id: supplier.id,
    name: supplier.name,
    contactPerson: supplier.contact_person,
    phone: supplier.phone,
    email: supplier.email ?? '',
    address: supplier.address,
    country: supplier.country ?? 'Nepal',
    currency: supplier.currency ?? 'NPR',
    category: supplier.category ?? 'General',
    openingBalance: supplier.opening_balance ?? 0,
    panVat: supplier.pan_vat ?? '',
    notes: supplier.notes,
    isActive: supplier.is_active,
    createdAt: supplier.created_at,
    updatedAt: supplier.updated_at,
  };
}

export type SupplierPurchaseSummary = {
  supplier_id: string;
  supplier_name: string;
  total_purchases: number;
  total_purchased: number;
  total_paid: number;
  outstanding: number;
  unpaid_purchases: number;
};

export const initialSuppliers: Supplier[] = [
  {
    id: 'SUP-001',
    name: 'Sonbarsa Sublimation Supplier',
    contactPerson: 'Sales Team',
    phone: '9876543210',
    email: '',
    address: 'Sonbarsa, Bihar, India',
    country: 'India',
    currency: 'INR',
    category: 'Sublimation Products',
    openingBalance: 0,
    notes: 'Mugs, bottles and sublimation blanks.',
    panVat: '',
    isActive: true,
  },
  {
    id: 'SUP-002',
    name: 'Printing Materials Supplier',
    contactPerson: 'Sales Representative',
    phone: '9800000001',
    email: '',
    address: 'Kathmandu, Nepal',
    country: 'Nepal',
    currency: 'NPR',
    category: 'Printing Materials',
    openingBalance: 0,
    notes: 'Sublimation ink and paper.',
    panVat: '',
    isActive: true,
  },
  {
    id: 'SUP-003',
    name: 'Packaging Supplier',
    contactPerson: 'Sales Team',
    phone: '9800000002',
    email: '',
    address: 'Birgunj, Nepal',
    country: 'Nepal',
    currency: 'NPR',
    category: 'Packaging',
    openingBalance: 0,
    notes: 'Boxes, bubble wrap and courier packaging.',
    panVat: '',
    isActive: true,
  },
];

export type PurchaseStatus =
  | 'Draft'
  | 'Ordered'
  | 'Partially Received'
  | 'Received'
  | 'Cancelled';

export type PurchasePayment = {
  paymentId: string;
  amount: number;
  paymentDate: string;
  paymentMethod:
    | 'Cash'
    | 'Bank Transfer'
    | 'eSewa'
    | 'Khalti'
    | 'Other';
  reference: string;
  notes: string;
  createdAt: string;
};

export type PurchaseOrder = {
  id: string;
  supplierId: string;
  supplierName: string;
  date: string;
  expectedDate: string;
  currency: 'NPR' | 'INR';
  exchangeRate: number;
  items: {
    inventoryItemId: string;
    itemName: string;
    quantity: number;
    unitCost: number;
    receivedQuantity: number;
  }[];
  subtotal: number;
  additionalCharges: number;
  total: number;
  nprEquivalent: number;
  paidAmount: number;
  payments: PurchasePayment[];
  status: PurchaseStatus;
  notes: string;
};


export type PurchaseApiResponse = {
  id: string;
  purchase_number: string;
  supplier_id: string;
  supplier_name: string;
  purchase_date: string;
  expected_date: string;
  currency: 'NPR' | 'INR';
  exchange_rate: number;
  npr_equivalent: number;

  items: {
    inventory_item_id: string;
    item_name: string;
    sku?: string;
    quantity: number;
    received_quantity: number;
    unit_cost: number;
    total: number;
  }[];

  subtotal: number;
  discount: number;
  tax: number;
  shipping_cost: number;
  grand_total: number;
  total_paid: number;

  payments?: {
    payment_id: string;
    amount: number;
    payment_date: string;
    payment_method:
      | 'Cash'
      | 'Bank Transfer'
      | 'eSewa'
      | 'Khalti'
      | 'Other';
    reference: string;
    notes: string;
    created_at: string;
  }[];

  outstanding: number;
  payment_status: 'Unpaid' | 'Partially Paid' | 'Paid';
  status: PurchaseStatus;
  notes: string;
};

export function mapPurchaseFromApi(
  purchase: PurchaseApiResponse
): PurchaseOrder {
  return {
    id: purchase.id,
    supplierId: purchase.supplier_id,
    supplierName: purchase.supplier_name,
    date: purchase.purchase_date,
    expectedDate: purchase.expected_date ?? '',
    currency: purchase.currency ?? 'NPR',
    exchangeRate: purchase.exchange_rate ?? 1,
    items: purchase.items.map(item => ({
      inventoryItemId: item.inventory_item_id,
      itemName: item.item_name,
      quantity: item.quantity,
      unitCost: item.unit_cost,
      receivedQuantity: item.received_quantity,
    })),
    subtotal: purchase.subtotal,
    additionalCharges:
      purchase.tax + purchase.shipping_cost - purchase.discount,
    total: purchase.grand_total,
    nprEquivalent:
      purchase.npr_equivalent ||
      purchase.grand_total * (purchase.exchange_rate ?? 1),
    paidAmount: purchase.total_paid,
    payments: (purchase.payments ?? []).map(payment => ({
  paymentId: payment.payment_id,
  amount: payment.amount,
  paymentDate: payment.payment_date,
  paymentMethod: payment.payment_method,
  reference: payment.reference ?? '',
  notes: payment.notes ?? '',
  createdAt: payment.created_at,
})),
    status: purchase.status,
    notes: purchase.notes ?? '',
  };
}


export const initialPurchases: PurchaseOrder[] = [
  {
    id: 'PO-001',
    supplierId: 'SUP-001',
    supplierName: 'Sonbarsa Sublimation Supplier',
    date: '2026-11-07',
    expectedDate: '2026-11-12',
    currency: 'INR',
    exchangeRate: 1.6,
    items: [
      {
        inventoryItemId: 'INV-001',
        itemName: '11oz White Sublimation Mug',
        quantity: 50,
        unitCost: 75,
        receivedQuantity: 0,
      },
    ],
    subtotal: 3750,
    additionalCharges: 150,
    total: 3900,
    nprEquivalent: 6240,
    paidAmount: 0,
    payments: [],
    status: 'Ordered',
    notes: 'Illustrative cross-border purchase.',
  },
  {
    id: 'PO-002',
    supplierId: 'SUP-002',
    supplierName: 'Printing Materials Supplier',
    date: '2026-11-05',
    expectedDate: '2026-11-06',
    currency: 'NPR',
    exchangeRate: 1,
    items: [
      {
        inventoryItemId: 'INV-004',
        itemName: 'Sublimation Paper A4',
        quantity: 100,
        unitCost: 3,
        receivedQuantity: 100,
      },
    ],
    subtotal: 300,
    additionalCharges: 0,
    total: 300,
    nprEquivalent: 300,
    paidAmount: 300,
    payments: [],
    status: 'Received',
    notes: 'Illustrative local purchase.',
  },
];

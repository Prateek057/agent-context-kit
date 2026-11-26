package com.acme.orders;

import com.acme.billing.Invoice;
import com.acme.billing.InvoiceService;

public class OrderService {
    public Invoice place() { return new InvoiceService().create(); }
}

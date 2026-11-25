package com.acme.billing;

import com.acme.customer.Customer;
import com.acme.invoice.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

@Service
public class BillingService {
    @Autowired
    private InvoiceRepository invoices;

    @Autowired(required = false)
    @Qualifier("legacy")
    protected Customer.Lookup lookup;

    // TODO: remove once invoices move to the new ledger
    @Deprecated
    public void bill(Customer c) {
        try {
            invoices.save(new Invoice(c));
        } catch (Exception e) {
            e.printStackTrace();
        }
    }
}

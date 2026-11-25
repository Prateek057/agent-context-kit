package com.acme.customer;

import com.acme.billing.BillingService;

public class Customer {
    /* FIXME: the name may be null for imported customers */
    String name;
    public interface Lookup { Customer find(String id); }
    @SuppressWarnings("unchecked")
    void touch(BillingService s) { System.out.println("touch " + name); }
}

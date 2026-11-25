package com.acme.invoice;

import org.springframework.stereotype.Repository;

@Repository
public class InvoiceRepository {
    private final javax.sql.DataSource ds;
    public InvoiceRepository(javax.sql.DataSource ds) { this.ds = ds; }
    public void save(Invoice i) { }
}

package com.acme.report;

import com.acme.invoice.Invoice;
import org.springframework.stereotype.Service;

@Service
public class ReportService {
    // HACK: report is built from invoices directly
    private final Invoice sample;
    public ReportService(Invoice sample) { this.sample = sample; }
}

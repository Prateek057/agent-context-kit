package com.acme.notify

import com.acme.report.ReportService
import org.springframework.beans.factory.annotation.Autowired
import org.springframework.stereotype.Component

@Component
class Notifier {
    @Autowired
    lateinit var reports: ReportService
}

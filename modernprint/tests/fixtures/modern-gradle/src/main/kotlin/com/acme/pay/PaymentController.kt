package com.acme.pay

import jakarta.validation.Valid
import org.springframework.web.bind.annotation.*

@RestController
class PaymentController {
    @PostMapping("/payments")
    fun pay(@Valid @RequestBody req: String): String = req
}

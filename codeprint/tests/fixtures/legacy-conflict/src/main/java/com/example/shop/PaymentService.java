package com.example.shop;

import org.springframework.stereotype.Service;

@Service
public class PaymentService {

    private final PaymentRepository repository;

    public PaymentService(PaymentRepository repository) {
        this.repository = repository;
    }

    public Payment find(String id) {
        return repository.findById(id).orElseThrow();
    }
}

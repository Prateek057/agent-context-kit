package com.acme.orders;

import javax.validation.Valid;
import javax.servlet.http.HttpServletRequest;
import javax.crypto.Cipher;
import org.springframework.web.bind.annotation.*;

@RestController
@RequestMapping("/orders")
public class OrderController {
    private final OrderService service;
    public OrderController(OrderService service) { this.service = service; }

    @PostMapping("/{id}/cancel")
    public Order cancel(@PathVariable long id, HttpServletRequest req) { return service.cancel(id); }

    @GetMapping(value = "/{id}")
    public Order get(@PathVariable long id) { return service.find(id); }
}

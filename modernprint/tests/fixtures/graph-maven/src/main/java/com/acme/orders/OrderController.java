package com.acme.orders;

public class OrderController {
    private final OrderService service = new OrderService();

    public void post() { service.place(); }
}

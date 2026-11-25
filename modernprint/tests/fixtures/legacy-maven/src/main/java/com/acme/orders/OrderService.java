package com.acme.orders;

import javax.ejb.Stateless;
import javax.transaction.Transactional;

@Stateless
public class OrderService {
    @Transactional
    public Order cancel(long id) {
        Order o = find(id);
        if ("SHIPPED".equals(o.status)) throw new IllegalStateException("shipped orders cannot be cancelled");
        o.status = "CANCELLED";
        return o;
    }
    public Order find(long id) { return new Order(); }
}

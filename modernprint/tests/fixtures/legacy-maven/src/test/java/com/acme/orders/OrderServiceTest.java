package com.acme.orders;

import org.junit.Test;
import static org.mockito.Mockito.mock;

public class OrderServiceTest {
    @Test public void cancelsOpenOrder() { new OrderService().cancel(1); }
}

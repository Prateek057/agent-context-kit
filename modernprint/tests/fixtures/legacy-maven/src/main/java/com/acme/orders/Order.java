package com.acme.orders;

import javax.persistence.Entity;
import javax.persistence.Id;
import javax.validation.constraints.Max;

@Entity
public class Order {
    @Id long id;
    @Max(50) int quantity;
    String status;
}

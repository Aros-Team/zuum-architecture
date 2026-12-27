// Example JUnit 5 test with architecture annotations in comments only.
// Illustrative snippet: replace the body with a real architectural assertion.

// @architecture-module orders
// @architecture-layer application
package com.example.orders;

import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

class OrdersBoundaryTest {

    // @architecture-rule EXAMPLE-ARCH-002
    @Test
    void ordersBoundariesAreCovered() {
        assertTrue(true, "placeholder for a real architectural assertion");
    }
}

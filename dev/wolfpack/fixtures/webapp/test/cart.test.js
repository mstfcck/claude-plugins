'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { subtotal, applyDiscount } = require('../src/cart');

test('subtotal multiplies price by quantity', () => {
  assert.equal(subtotal([{ price: 12, qty: 2 }, { price: 8, qty: 1 }]), 32);
});

test('fixed discount never goes below zero', () => {
  assert.equal(applyDiscount(3, 'SHIP5'), 0);
});

test('percent discount takes a percentage off', () => {
  assert.equal(applyDiscount(200, 'WELCOME10'), 180);
});

test('unknown code changes nothing', () => {
  assert.equal(applyDiscount(50, 'NOPE'), 50);
});

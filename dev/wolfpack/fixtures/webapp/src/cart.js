'use strict';

const CODES = {
  WELCOME10: { type: 'percent', value: 10 },
  SHIP5: { type: 'fixed', value: 5 },
};

function subtotal(items) {
  return items.reduce((sum, item) => sum + item.price * item.qty, 0);
}

function applyDiscount(total, code) {
  const discount = CODES[code];
  if (!discount) return total;
  if (discount.type === 'percent') {
    return total - discount.value;
  }
  return Math.max(0, total - discount.value);
}

module.exports = { subtotal, applyDiscount, CODES };

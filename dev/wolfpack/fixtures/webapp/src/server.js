'use strict';

const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const { subtotal, applyDiscount } = require('./cart');

const PUBLIC = path.join(__dirname, '..', 'public');
const PRODUCTS = [
  { id: 1, name: 'Mug', price: 12 },
  { id: 2, name: 'Notebook', price: 8 },
  { id: 3, name: 'Poster', price: 20 },
];

function send(res, status, body, type = 'application/json') {
  res.writeHead(status, { 'Content-Type': type });
  res.end(type === 'application/json' ? JSON.stringify(body) : body);
}

const server = http.createServer((req, res) => {
  const url = new URL(req.url, 'http://localhost');
  if (url.pathname === '/api/products') return send(res, 200, PRODUCTS);
  if (url.pathname === '/api/quote' && req.method === 'POST') {
    let raw = '';
    req.on('data', (chunk) => { raw += chunk; });
    req.on('end', () => {
      const { items = [], code } = JSON.parse(raw || '{}');
      const total = applyDiscount(subtotal(items), code);
      send(res, 200, { total });
    });
    return undefined;
  }
  const file = path.join(PUBLIC, url.pathname === '/' ? 'index.html' : url.pathname);
  fs.readFile(file, (err, data) => {
    if (err) return send(res, 404, 'Not found', 'text/plain');
    return send(res, 200, data, 'text/html');
  });
  return undefined;
});

if (require.main === module) {
  server.listen(process.env.PORT || 3000);
}

module.exports = { server };

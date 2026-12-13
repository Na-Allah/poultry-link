# 01 — Overview

## Problem
- Poultry farmers struggle to find reliable buyers for birds, eggs and related produce.
- Buyers struggle to find quality, farm-direct poultry and feed, and fear being cheated online.

## Goal
A trusted marketplace where sellers list products, buyers order, and money is **held securely until the buyer confirms receipt**.

## Users / roles
| Role | Can do |
|---|---|
| Buyer | Browse, search, order, pay, confirm receipt, review, open dispute |
| Seller | Create seller profile, list products, manage stock, fulfil orders, receive payout |
| Admin | Verify sellers, resolve disputes, moderate listings (via Django admin in v1) |

A single account can be both buyer and seller (seller profile is optional add-on).

## Product categories (v1)
- **Live birds**: broilers, layers, cockerels, turkeys, ducks, day-old chicks
- **Eggs**
- **Feeds & supplements**: starter, grower, finisher, layer mash, additives

## Core user stories
1. As a user I can register/login with email or phone (OTP for phone).
2. As a seller I can create a profile (farm name, state/LGA, phone) and get verified by admin.
3. As a seller I can create, edit, pause listings with photos, price, unit, quantity, location.
4. As a buyer I can browse and filter by category, state, price, and search by keyword.
5. As a buyer I can order from one seller at a time and pay online.
6. As a buyer, my payment is held until I confirm delivery (or auto-confirm after 72h).
7. As a seller I get paid after confirmation, minus platform commission.
8. As a buyer I can open a dispute before confirmation; admin resolves.
9. As a buyer I can rate a seller after a completed order.

## Non-goals (v1)
See "Out of scope" in `AGENTS.md`.

## Success criteria
A buyer can find a listing, pay, receive goods, confirm, and the seller is paid — end to end, with every payment state change auditable.

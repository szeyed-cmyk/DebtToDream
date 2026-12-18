-- DebtToDream Planner - optional sample data (the app's demo mode seeds this automatically).
-- Developer: Syed Abue Tayeb Al-Zeyed
-- Adds sample debts, goals and a wedding budget for the account with id 1 (create it first on the setup page).
-- Works on SQLite and PostgreSQL.
UPDATE users SET extra_payment = 300.00, strategy = 'avalanche', currency = 'USD' WHERE id = 1;
INSERT INTO debts (user_id, name, kind, balance, apr, min_payment, created_at) VALUES
 (1, 'Visa Credit Card', 'credit_card', 6850.00, 24.99, 205.00, CURRENT_TIMESTAMP),
 (1, 'Car Loan - Honda Civic', 'car_loan', 14200.00, 6.90, 389.00, CURRENT_TIMESTAMP),
 (1, 'Student Loan', 'student_loan', 22500.00, 5.50, 255.00, CURRENT_TIMESTAMP),
 (1, 'Personal Loan', 'personal_loan', 4300.00, 11.50, 160.00, CURRENT_TIMESTAMP);
INSERT INTO savings_goals (user_id, name, target_amount, target_date, current_saved, created_at) VALUES
 (1, 'Wedding Fund', 26000.00, '2028-02-12', 13250.00, CURRENT_TIMESTAMP),
 (1, 'Emergency Fund', 10000.00, '2028-06-01', 4050.00, CURRENT_TIMESTAMP);
INSERT INTO events (user_id, name, event_date, total_budget, goal_id, created_at)
 SELECT 1, 'Emma & Liam''s Wedding', '2028-02-12', 26000.00, id, CURRENT_TIMESTAMP FROM savings_goals WHERE user_id = 1 AND name = 'Wedding Fund';
INSERT INTO budget_categories (user_id, event_id, name, planned, actual, sort)
 SELECT 1, e.id, c.name, c.planned, c.actual, c.sort FROM events e CROSS JOIN (
  SELECT 'Venue' AS name, 8500.00 AS planned, 8500.00 AS actual, 0 AS sort UNION ALL
  SELECT 'Catering', 6800.00, 2400.00, 1 UNION ALL SELECT 'Attire', 2600.00, 2950.00, 2 UNION ALL
  SELECT 'Photography/Video', 2800.00, 1000.00, 3 UNION ALL SELECT 'Flowers & Decor', 1500.00, 0.00, 4 UNION ALL
  SELECT 'Music/Entertainment', 1400.00, 500.00, 5 UNION ALL SELECT 'Rings', 1200.00, 1350.00, 6 UNION ALL
  SELECT 'Invitations', 400.00, 420.00, 7 UNION ALL SELECT 'Transport', 500.00, 0.00, 8 UNION ALL
  SELECT 'Other', 300.00, 120.00, 9) c
 WHERE e.user_id = 1 AND e.name = 'Emma & Liam''s Wedding';

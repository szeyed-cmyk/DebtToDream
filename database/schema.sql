-- DebtToDream Planner v1.1.4 - database schema (created and migrated automatically on first start; this file is for reference)
-- Developer: Syed Abue Tayeb Al-Zeyed

-- Upgrading an existing v1.1.x database: the app adds missing columns itself on startup.
-- Manual equivalent:  ALTER TABLE users ADD COLUMN plan_title VARCHAR(80) NOT NULL DEFAULT 'My Plan';
-- Manual equivalent:  ALTER TABLE users ADD COLUMN recovery_code_hash VARCHAR(255);
-- Old email columns and the old password_reset_tokens table from v1.1.0-v1.1.3 are left unused.

-- ============================== SQLite ==============================
CREATE TABLE users (
	id INTEGER NOT NULL, 
	username VARCHAR(40) NOT NULL, 
	display_name VARCHAR(80) NOT NULL, 
	plan_title VARCHAR(80) DEFAULT 'My Plan' NOT NULL, 
	password_hash VARCHAR(255) NOT NULL, 
	recovery_code_hash VARCHAR(255), 
	is_admin BOOLEAN NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	is_demo BOOLEAN NOT NULL, 
	currency VARCHAR(3) NOT NULL, 
	strategy VARCHAR(10) NOT NULL, 
	extra_payment NUMERIC(14, 2) NOT NULL, 
	created_at DATETIME NOT NULL, 
	last_login DATETIME, 
	PRIMARY KEY (id)
);
CREATE UNIQUE INDEX ix_users_username ON users (username);
CREATE TABLE debts (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	name VARCHAR(80) NOT NULL, 
	kind VARCHAR(20) NOT NULL, 
	balance NUMERIC(14, 2) NOT NULL, 
	apr NUMERIC(6, 2) NOT NULL, 
	min_payment NUMERIC(14, 2) NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX ix_debts_user_id ON debts (user_id);
CREATE TABLE savings_goals (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	name VARCHAR(80) NOT NULL, 
	target_amount NUMERIC(14, 2) NOT NULL, 
	target_date DATE NOT NULL, 
	current_saved NUMERIC(14, 2) NOT NULL, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX ix_savings_goals_user_id ON savings_goals (user_id);
CREATE TABLE snapshots (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	snap_date DATE NOT NULL, 
	total_debt NUMERIC(14, 2) NOT NULL, 
	total_saved NUMERIC(14, 2) NOT NULL, 
	payment_made NUMERIC(14, 2) NOT NULL, 
	note VARCHAR(120) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);
CREATE INDEX ix_snapshots_user_id ON snapshots (user_id);
CREATE TABLE deposits (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	goal_id INTEGER NOT NULL, 
	amount NUMERIC(14, 2) NOT NULL, 
	deposit_date DATE NOT NULL, 
	note VARCHAR(120) NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(goal_id) REFERENCES savings_goals (id) ON DELETE CASCADE
);
CREATE INDEX ix_deposits_goal_id ON deposits (goal_id);
CREATE INDEX ix_deposits_user_id ON deposits (user_id);
CREATE TABLE events (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	name VARCHAR(80) NOT NULL, 
	event_date DATE NOT NULL, 
	total_budget NUMERIC(14, 2) NOT NULL, 
	goal_id INTEGER, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(goal_id) REFERENCES savings_goals (id) ON DELETE SET NULL
);
CREATE INDEX ix_events_user_id ON events (user_id);
CREATE TABLE budget_categories (
	id INTEGER NOT NULL, 
	user_id INTEGER NOT NULL, 
	event_id INTEGER NOT NULL, 
	name VARCHAR(60) NOT NULL, 
	planned NUMERIC(14, 2) NOT NULL, 
	actual NUMERIC(14, 2) NOT NULL, 
	sort INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
	FOREIGN KEY(event_id) REFERENCES events (id) ON DELETE CASCADE
);
CREATE INDEX ix_budget_categories_event_id ON budget_categories (event_id);
CREATE INDEX ix_budget_categories_user_id ON budget_categories (user_id);

-- ============================== PostgreSQL ==============================
-- Run inside PostgreSQL only (uncomment):
-- CREATE TABLE users (
-- 	id SERIAL NOT NULL, 
-- 	username VARCHAR(40) NOT NULL, 
-- 	display_name VARCHAR(80) NOT NULL, 
-- 	plan_title VARCHAR(80) DEFAULT 'My Plan' NOT NULL, 
-- 	password_hash VARCHAR(255) NOT NULL, 
-- 	recovery_code_hash VARCHAR(255), 
-- 	is_admin BOOLEAN NOT NULL, 
-- 	is_active BOOLEAN NOT NULL, 
-- 	is_demo BOOLEAN NOT NULL, 
-- 	currency VARCHAR(3) NOT NULL, 
-- 	strategy VARCHAR(10) NOT NULL, 
-- 	extra_payment NUMERIC(14, 2) NOT NULL, 
-- 	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
-- 	last_login TIMESTAMP WITHOUT TIME ZONE, 
-- 	PRIMARY KEY (id)
-- );
-- CREATE UNIQUE INDEX ix_users_username ON users (username);
-- CREATE TABLE debts (
-- 	id SERIAL NOT NULL, 
-- 	user_id INTEGER NOT NULL, 
-- 	name VARCHAR(80) NOT NULL, 
-- 	kind VARCHAR(20) NOT NULL, 
-- 	balance NUMERIC(14, 2) NOT NULL, 
-- 	apr NUMERIC(6, 2) NOT NULL, 
-- 	min_payment NUMERIC(14, 2) NOT NULL, 
-- 	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
-- 	PRIMARY KEY (id), 
-- 	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
-- );
-- CREATE INDEX ix_debts_user_id ON debts (user_id);
-- CREATE TABLE savings_goals (
-- 	id SERIAL NOT NULL, 
-- 	user_id INTEGER NOT NULL, 
-- 	name VARCHAR(80) NOT NULL, 
-- 	target_amount NUMERIC(14, 2) NOT NULL, 
-- 	target_date DATE NOT NULL, 
-- 	current_saved NUMERIC(14, 2) NOT NULL, 
-- 	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
-- 	PRIMARY KEY (id), 
-- 	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
-- );
-- CREATE INDEX ix_savings_goals_user_id ON savings_goals (user_id);
-- CREATE TABLE snapshots (
-- 	id SERIAL NOT NULL, 
-- 	user_id INTEGER NOT NULL, 
-- 	snap_date DATE NOT NULL, 
-- 	total_debt NUMERIC(14, 2) NOT NULL, 
-- 	total_saved NUMERIC(14, 2) NOT NULL, 
-- 	payment_made NUMERIC(14, 2) NOT NULL, 
-- 	note VARCHAR(120) NOT NULL, 
-- 	PRIMARY KEY (id), 
-- 	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
-- );
-- CREATE INDEX ix_snapshots_user_id ON snapshots (user_id);
-- CREATE TABLE deposits (
-- 	id SERIAL NOT NULL, 
-- 	user_id INTEGER NOT NULL, 
-- 	goal_id INTEGER NOT NULL, 
-- 	amount NUMERIC(14, 2) NOT NULL, 
-- 	deposit_date DATE NOT NULL, 
-- 	note VARCHAR(120) NOT NULL, 
-- 	PRIMARY KEY (id), 
-- 	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
-- 	FOREIGN KEY(goal_id) REFERENCES savings_goals (id) ON DELETE CASCADE
-- );
-- CREATE INDEX ix_deposits_goal_id ON deposits (goal_id);
-- CREATE INDEX ix_deposits_user_id ON deposits (user_id);
-- CREATE TABLE events (
-- 	id SERIAL NOT NULL, 
-- 	user_id INTEGER NOT NULL, 
-- 	name VARCHAR(80) NOT NULL, 
-- 	event_date DATE NOT NULL, 
-- 	total_budget NUMERIC(14, 2) NOT NULL, 
-- 	goal_id INTEGER, 
-- 	created_at TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
-- 	PRIMARY KEY (id), 
-- 	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
-- 	FOREIGN KEY(goal_id) REFERENCES savings_goals (id) ON DELETE SET NULL
-- );
-- CREATE INDEX ix_events_user_id ON events (user_id);
-- CREATE TABLE budget_categories (
-- 	id SERIAL NOT NULL, 
-- 	user_id INTEGER NOT NULL, 
-- 	event_id INTEGER NOT NULL, 
-- 	name VARCHAR(60) NOT NULL, 
-- 	planned NUMERIC(14, 2) NOT NULL, 
-- 	actual NUMERIC(14, 2) NOT NULL, 
-- 	sort INTEGER NOT NULL, 
-- 	PRIMARY KEY (id), 
-- 	FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
-- 	FOREIGN KEY(event_id) REFERENCES events (id) ON DELETE CASCADE
-- );
-- CREATE INDEX ix_budget_categories_event_id ON budget_categories (event_id);
-- CREATE INDEX ix_budget_categories_user_id ON budget_categories (user_id);

-- ============================================
-- PostgreSQL Row-Level Security (RLS) Setup
-- ============================================
-- This script enforces tenant isolation at the DATABASE level.
-- Even if application code has bugs, tenants CANNOT access each other's data.
-- ============================================

-- Enable UUID extension if not already enabled
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================
-- 1. ORDERS TABLE - RLS POLICIES
-- ============================================

ALTER TABLE orders ENABLE ROW LEVEL SECURITY;

-- Policy: Users can only see orders from their own tenant
CREATE POLICY tenant_isolation_orders_select ON orders
    FOR SELECT
    USING (tenant_id = current_setting('app.tenant_id', true)::uuid);

-- Policy: Users can only insert orders for their own tenant
CREATE POLICY tenant_isolation_orders_insert ON orders
    FOR INSERT
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);

-- Policy: Users can only update orders from their own tenant
CREATE POLICY tenant_isolation_orders_update ON orders
    FOR UPDATE
    USING (tenant_id = current_setting('app.tenant_id', true)::uuid)
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);

-- Policy: Users can only delete orders from their own tenant
CREATE POLICY tenant_isolation_orders_delete ON orders
    FOR DELETE
    USING (tenant_id = current_setting('app.tenant_id', true)::uuid);

-- Superadmin bypass policy (optional - for platform admins)
CREATE POLICY superadmin_bypass_orders ON orders
    FOR ALL
    USING (current_setting('app.user_role', true) = 'superadmin');

-- ============================================
-- 2. USERS TABLE - RLS POLICIES
-- ============================================

ALTER TABLE users ENABLE ROW LEVEL SECURITY;

-- Policy: Users can see other users in their tenant
CREATE POLICY tenant_isolation_users_select ON users
    FOR SELECT
    USING (
        tenant_id = current_setting('app.tenant_id', true)::uuid 
        OR current_setting('app.user_role', true) = 'superadmin'
    );

-- Policy: Users can only be created in their tenant
CREATE POLICY tenant_isolation_users_insert ON users
    FOR INSERT
    WITH CHECK (
        tenant_id = current_setting('app.tenant_id', true)::uuid
        OR current_setting('app.user_role', true) = 'superadmin'
    );

-- Policy: Users can only update users in their tenant
CREATE POLICY tenant_isolation_users_update ON users
    FOR UPDATE
    USING (
        tenant_id = current_setting('app.tenant_id', true)::uuid
        OR current_setting('app.user_role', true) = 'superadmin'
    )
    WITH CHECK (
        tenant_id = current_setting('app.tenant_id', true)::uuid
        OR current_setting('app.user_role', true) = 'superadmin'
    );

-- Policy: Users can only delete users in their tenant
CREATE POLICY tenant_isolation_users_delete ON users
    FOR DELETE
    USING (
        tenant_id = current_setting('app.tenant_id', true)::uuid
        OR current_setting('app.user_role', true) = 'superadmin'
    );

-- ============================================
-- 3. MENU_ITEMS TABLE - RLS POLICIES
-- ============================================

ALTER TABLE menu_items ENABLE ROW LEVEL SECURITY;

-- Policy: Select menu items from own tenant
CREATE POLICY tenant_isolation_menu_select ON menu_items
    FOR SELECT
    USING (tenant_id = current_setting('app.tenant_id', true)::uuid);

-- Policy: Insert menu items for own tenant
CREATE POLICY tenant_isolation_menu_insert ON menu_items
    FOR INSERT
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);

-- Policy: Update menu items from own tenant
CREATE POLICY tenant_isolation_menu_update ON menu_items
    FOR UPDATE
    USING (tenant_id = current_setting('app.tenant_id', true)::uuid)
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);

-- Policy: Delete menu items from own tenant
CREATE POLICY tenant_isolation_menu_delete ON menu_items
    FOR DELETE
    USING (tenant_id = current_setting('app.tenant_id', true)::uuid);

-- ============================================
-- 4. ORDER_ITEMS TABLE - RLS POLICIES
-- ============================================

ALTER TABLE order_items ENABLE ROW LEVEL SECURITY;

-- Policy: Order items follow parent order's tenant
CREATE POLICY tenant_isolation_order_items_select ON order_items
    FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM orders 
            WHERE orders.id = order_items.order_id 
            AND orders.tenant_id = current_setting('app.tenant_id', true)::uuid
        )
    );

CREATE POLICY tenant_isolation_order_items_insert ON order_items
    FOR INSERT
    WITH CHECK (
        EXISTS (
            SELECT 1 FROM orders 
            WHERE orders.id = order_items.order_id 
            AND orders.tenant_id = current_setting('app.tenant_id', true)::uuid
        )
    );

CREATE POLICY tenant_isolation_order_items_update ON order_items
    FOR UPDATE
    USING (
        EXISTS (
            SELECT 1 FROM orders 
            WHERE orders.id = order_items.order_id 
            AND orders.tenant_id = current_setting('app.tenant_id', true)::uuid
        )
    );

CREATE POLICY tenant_isolation_order_items_delete ON order_items
    FOR DELETE
    USING (
        EXISTS (
            SELECT 1 FROM orders 
            WHERE orders.id = order_items.order_id 
            AND orders.tenant_id = current_setting('app.tenant_id', true)::uuid
        )
    );

-- ============================================
-- 5. DELIVERIES TABLE - RLS POLICIES
-- ============================================

ALTER TABLE deliveries ENABLE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation_deliveries_select ON deliveries
    FOR SELECT
    USING (tenant_id = current_setting('app.tenant_id', true)::uuid);

CREATE POLICY tenant_isolation_deliveries_insert ON deliveries
    FOR INSERT
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);

CREATE POLICY tenant_isolation_deliveries_update ON deliveries
    FOR UPDATE
    USING (tenant_id = current_setting('app.tenant_id', true)::uuid)
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);

CREATE POLICY tenant_isolation_deliveries_delete ON deliveries
    FOR DELETE
    USING (tenant_id = current_setting('app.tenant_id', true)::uuid);

-- ============================================
-- 6. PAYMENTS TABLE - RLS POLICIES
-- ============================================

ALTER TABLE payments ENABLE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation_payments_select ON payments
    FOR SELECT
    USING (tenant_id = current_setting('app.tenant_id', true)::uuid);

CREATE POLICY tenant_isolation_payments_insert ON payments
    FOR INSERT
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);

CREATE POLICY tenant_isolation_payments_update ON payments
    FOR UPDATE
    USING (tenant_id = current_setting('app.tenant_id', true)::uuid)
    WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);

CREATE POLICY tenant_isolation_payments_delete ON payments
    FOR DELETE
    USING (tenant_id = current_setting('app.tenant_id', true)::uuid);

-- ============================================
-- 7. RESTAURANTS TABLE - RLS POLICIES
-- ============================================

ALTER TABLE restaurants ENABLE ROW LEVEL SECURITY;

-- Restaurants are tenant-scoped but visible to their own tenant
CREATE POLICY tenant_isolation_restaurants_select ON restaurants
    FOR SELECT
    USING (id = current_setting('app.tenant_id', true)::uuid);

CREATE POLICY tenant_isolation_restaurants_update ON restaurants
    FOR UPDATE
    USING (id = current_setting('app.tenant_id', true)::uuid);

-- ============================================
-- HELPER FUNCTIONS
-- ============================================

-- Function to set tenant context for a session
CREATE OR REPLACE FUNCTION set_tenant_context(p_tenant_id uuid, p_user_role text DEFAULT 'customer')
RETURNS void AS $$
BEGIN
    PERFORM set_config('app.tenant_id', p_tenant_id::text, false);
    PERFORM set_config('app.user_role', p_user_role, false);
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Function to get current tenant ID
CREATE OR REPLACE FUNCTION get_current_tenant_id()
RETURNS uuid AS $$
BEGIN
    RETURN current_setting('app.tenant_id', true)::uuid;
EXCEPTION
    WHEN OTHERS THEN
        RETURN NULL;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- Function to verify tenant isolation is working
CREATE OR REPLACE FUNCTION verify_tenant_isolation()
RETURNS boolean AS $$
DECLARE
    tenant_val text;
BEGIN
    tenant_val := current_setting('app.tenant_id', true);
    IF tenant_val IS NULL OR tenant_val = '' THEN
        RAISE EXCEPTION 'Tenant context not set - potential security breach';
    END IF;
    RETURN TRUE;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- ============================================
-- INDEXES FOR RLS PERFORMANCE
-- ============================================

-- Ensure all tenant_id columns are indexed for fast RLS checks
CREATE INDEX IF NOT EXISTS idx_orders_tenant_id ON orders(tenant_id);
CREATE INDEX IF NOT EXISTS idx_users_tenant_id ON users(tenant_id);
CREATE INDEX IF NOT EXISTS idx_menu_items_tenant_id ON menu_items(tenant_id);
CREATE INDEX IF NOT EXISTS idx_deliveries_tenant_id ON deliveries(tenant_id);
CREATE INDEX IF NOT EXISTS idx_payments_tenant_id ON payments(tenant_id);

-- Composite indexes for common queries
CREATE INDEX IF NOT EXISTS idx_orders_tenant_status ON orders(tenant_id, status);
CREATE INDEX IF NOT EXISTS idx_orders_tenant_created ON orders(tenant_id, created_at);
CREATE INDEX IF NOT EXISTS idx_menu_items_tenant_category ON menu_items(tenant_id, category);

-- ============================================
-- AUDIT TRIGGER FOR TENANT CHANGES
-- ============================================

-- Create audit log table for tenant isolation violations
CREATE TABLE IF NOT EXISTS tenant_isolation_audit (
    id SERIAL PRIMARY KEY,
    table_name TEXT NOT NULL,
    operation TEXT NOT NULL,
    attempted_tenant_id UUID,
    actual_tenant_id UUID,
    user_role TEXT,
    attempted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    success BOOLEAN DEFAULT FALSE
);

-- Trigger function to log tenant isolation attempts
CREATE OR REPLACE FUNCTION log_tenant_isolation_check()
RETURNS TRIGGER AS $$
DECLARE
    current_tenant uuid;
    entity_tenant uuid;
BEGIN
    current_tenant := current_setting('app.tenant_id', true)::uuid;
    
    IF TG_OP = 'INSERT' OR TG_OP = 'UPDATE' THEN
        entity_tenant := NEW.tenant_id;
    ELSIF TG_OP = 'DELETE' THEN
        entity_tenant := OLD.tenant_id;
    END IF;
    
    INSERT INTO tenant_isolation_audit (
        table_name, operation, attempted_tenant_id, actual_tenant_id, 
        user_role, success
    ) VALUES (
        TG_TABLE_NAME, TG_OP, current_tenant, entity_tenant,
        current_setting('app.user_role', true),
        (current_tenant = entity_tenant)
    );
    
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

-- Apply audit triggers to critical tables
DROP TRIGGER IF EXISTS trg_audit_orders_tenant ON orders;
CREATE TRIGGER trg_audit_orders_tenant
    AFTER INSERT OR UPDATE OR DELETE ON orders
    FOR EACH ROW EXECUTE FUNCTION log_tenant_isolation_check();

DROP TRIGGER IF EXISTS trg_audit_users_tenant ON users;
CREATE TRIGGER trg_audit_users_tenant
    AFTER INSERT OR UPDATE OR DELETE ON users
    FOR EACH ROW EXECUTE FUNCTION log_tenant_isolation_check();

-- ============================================
-- VERIFICATION QUERIES
-- ============================================

-- Test RLS is enabled on all tables
-- SELECT schemaname, tablename, rowsecurity 
-- FROM pg_tables 
-- WHERE schemaname = 'public' 
-- AND tablename IN ('orders', 'users', 'menu_items', 'deliveries', 'payments');

-- View all RLS policies
-- SELECT policyname, tablename, cmd, qual, with_check 
-- FROM pg_policies 
-- WHERE schemaname = 'public';

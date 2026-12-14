-- Ilova foydalanuvchisi va bazasini yaratish (idempotent)
DO $$
BEGIN
   IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'feedback_user') THEN
      CREATE ROLE feedback_user LOGIN PASSWORD 'feedback_pass';
   END IF;
END
$$;

SELECT 'CREATE DATABASE feedback_bot OWNER feedback_user'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'feedback_bot')\gexec

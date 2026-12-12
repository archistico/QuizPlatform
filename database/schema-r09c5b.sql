-- Create the stronger constraint first. Duplicates abort the entire migration.
CREATE UNIQUE INDEX one_open_session ON quiz_session(user_id) WHERE status='open';
DROP INDEX one_open_competitive;

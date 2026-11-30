-- v6.3: optional WhatsApp number an operator chooses to show citizens on their applications.
ALTER TABLE admin_users ADD COLUMN wa_number TEXT;

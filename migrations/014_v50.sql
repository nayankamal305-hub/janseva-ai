-- v5.0: point apply buttons at the verified direct application pages (checked 2026-11-29).
UPDATE schemes SET link='https://register.eshram.gov.in/', last_verified='2026-11-29' WHERE slug='eshram';
UPDATE schemes SET link='https://udyamregistration.gov.in/UdyamRegistration.aspx', last_verified='2026-11-29' WHERE slug='udyam';

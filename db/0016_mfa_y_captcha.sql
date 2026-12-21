-- Verificacion en dos pasos optativa por usuario y captcha tras fallos (0.15.0).
-- mfa_secret va CIFRADO (cifrado.py, proposito "mfa:<id>"): es un secreto que hay que poder recuperar.
-- mfa_recovery guarda solo resumenes de los codigos de recuperacion. fallos_login cuenta claves y codigos errados
-- de la cuenta desde cualquier IP: con 2 o mas el ingreso pide captcha. No bloquea la cuenta.
ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS fallos_login INTEGER NOT NULL DEFAULT 0;
ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS mfa_secret BYTEA;
ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS mfa_last_step BIGINT;
ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS mfa_recovery TEXT;

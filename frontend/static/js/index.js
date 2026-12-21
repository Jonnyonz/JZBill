// Pantalla de ingreso: alta del primer administrador o login.
'use strict';

document.addEventListener('DOMContentLoaded', async () => {
    const formLogin = document.getElementById('form-login');
    const formSetup = document.getElementById('form-setup');
    try {
        const estado = await api('/api/auth/setup/status');
        (estado.needs_setup ? formSetup : formLogin).classList.remove('oculto');
    } catch (e) {
        mostrarMensaje('No se pudo conectar con el servicio.', 'error');
        return;
    }

    const formMfa = document.getElementById('form-mfa');
    let ticket = null;

    function volverAlLogin() {
        ticket = null;
        document.getElementById('login-clave').value = '';
        formMfa.classList.add('oculto');
        formLogin.classList.remove('oculto');
        document.getElementById('login-clave').focus();
    }
    document.getElementById('mfa-volver').addEventListener('click', volverAlLogin);
    document.addEventListener('keydown', (ev) => {
        if (ev.key === 'Escape' && !formMfa.classList.contains('oculto')) volverAlLogin();
    });

    formLogin.addEventListener('submit', async (ev) => {
        ev.preventDefault();
        const boton = formLogin.querySelector('button');
        boton.disabled = true;
        try {
            const body = {
                usuario: document.getElementById('login-usuario').value,
                clave: document.getElementById('login-clave').value,
            };
            let r;
            try {
                r = await api('/api/auth/login', { method: 'POST', body });
            } catch (e) {
                // Tras varios fallos el servidor pide una prueba de trabajo: la resuelve el navegador solo y reintenta.
                if (!e.datos || !e.datos.captcha) throw e;
                body.captcha = await jzCaptcha(BASE + '/api/auth/captcha');
                r = await api('/api/auth/login', { method: 'POST', body });
            }
            if (r.mfa) {
                ticket = r.ticket;
                mostrarMensaje('', 'ok');
                formLogin.classList.add('oculto');
                formMfa.classList.remove('oculto');
                document.getElementById('mfa-codigo').value = '';
                document.getElementById('mfa-codigo').focus();
                return;
            }
            window.location.href = BASE + '/panel';
        } catch (e) {
            mostrarMensaje(e.message, 'error');
        } finally {
            boton.disabled = false;
        }
    });

    formMfa.addEventListener('submit', async (ev) => {
        ev.preventDefault();
        const boton = formMfa.querySelector('button[type=submit]');
        boton.disabled = true;
        try {
            await api('/api/auth/login/mfa', { method: 'POST', body: {
                ticket: ticket || '', codigo: document.getElementById('mfa-codigo').value.trim() } });
            window.location.href = BASE + '/panel';
        } catch (e) {
            mostrarMensaje(e.message, 'error');
            if (e.datos && e.datos.reiniciar) volverAlLogin();
            else { document.getElementById('mfa-codigo').value = ''; document.getElementById('mfa-codigo').focus(); }
        } finally {
            boton.disabled = false;
        }
    });

    formSetup.addEventListener('submit', async (ev) => {
        ev.preventDefault();
        const boton = formSetup.querySelector('button');
        boton.disabled = true;
        try {
            await api('/api/auth/setup/admin', { method: 'POST', body: {
                token: document.getElementById('setup-token').value,
                usuario: document.getElementById('setup-usuario').value,
                nombre: document.getElementById('setup-nombre').value,
                clave: document.getElementById('setup-clave').value,
            } });
            window.location.href = BASE + '/panel';
        } catch (e) {
            mostrarMensaje(e.message, 'error');
        } finally {
            boton.disabled = false;
        }
    });
});

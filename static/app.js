'use strict';
// El comportamiento interactivo está separado del HTML; funciona sin internet.
window.addEventListener('DOMContentLoaded', () => {
  const menu = document.querySelector('.mobile-menu');
  menu?.addEventListener('click', () => { const open = document.querySelector('.sidebar')?.classList.toggle('open'); menu.setAttribute('aria-expanded', String(Boolean(open))); });
  document.addEventListener('keydown', event => { if (event.key === 'Escape') { document.querySelector('.sidebar')?.classList.remove('open'); menu?.setAttribute('aria-expanded', 'false'); menu?.focus(); } });
  document.querySelectorAll('.dismiss-alert').forEach(btn => btn.addEventListener('click', () => btn.closest('.alert')?.remove()));
  document.querySelectorAll('form[data-confirm]').forEach(form => {
    form.addEventListener('submit', event => {
      if (!window.confirm(form.dataset.confirm || '¿Deseas continuar?')) event.preventDefault();
    });
  });
  const role = document.querySelector('#role');
  const doctorField = document.querySelector('#doctor-field');
  const doctorSelect = document.querySelector('#doctor_id');
  if (role && doctorField && doctorSelect) {
    const updateRole = () => {
      const isDoctor = role.value === 'medico';
      doctorField.hidden = !isDoctor;
      doctorSelect.required = isDoctor;
      if (!isDoctor) doctorSelect.value = '';
    };
    role.addEventListener('change', updateRole);
    updateRole();
  }
  // Los anchos de barras son visuales y se calculan de los conteos consultados en SQLite.
  const bars = [...document.querySelectorAll('.progress-fill')];
  const maximum = Math.max(1, ...bars.map(el => Number(el.dataset.size || 0)));
  bars.forEach(el => { el.style.width = `${100 * Number(el.dataset.size || 0) / maximum}%`; });
});

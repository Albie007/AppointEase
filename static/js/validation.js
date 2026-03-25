/**
 * Online Appointment Booking System - JavaScript
 * Form validation, dynamic UI, slot filtering
 */

document.addEventListener('DOMContentLoaded', () => {
  initAlerts();
  initNavbar();
  initFormValidation();
  initDateValidation();
  initAutoSubmitFilters();
});

// ─── Auto-dismiss alerts ───────────────────────────────────────────
function initAlerts() {
  document.querySelectorAll('.alert').forEach(alert => {
    // Close button
    const closeBtn = alert.querySelector('.alert-close');
    if (closeBtn) {
      closeBtn.addEventListener('click', () => dismissAlert(alert));
    }
    // Auto-dismiss after 5 seconds
    setTimeout(() => dismissAlert(alert), 5000);
  });
}

function dismissAlert(alert) {
  alert.style.transition = 'opacity 0.3s ease, transform 0.3s ease';
  alert.style.opacity = '0';
  alert.style.transform = 'translateY(-10px)';
  setTimeout(() => alert.remove(), 300);
}

// ─── Navbar toggle for mobile ─────────────────────────────────────
function initNavbar() {
  const toggle = document.querySelector('.navbar-toggle');
  const nav = document.querySelector('.navbar-nav');
  if (toggle && nav) {
    toggle.addEventListener('click', () => {
      nav.classList.toggle('open');
    });
  }
}

// ─── Form Validation ──────────────────────────────────────────────
function initFormValidation() {
  // Registration forms
  const registerForm = document.querySelector('#registerForm');
  if (registerForm) {
    registerForm.addEventListener('submit', validateRegisterForm);
  }

  const providerForm = document.querySelector('#providerForm');
  if (providerForm) {
    providerForm.addEventListener('submit', validateProviderForm);
  }

  const loginForm = document.querySelector('#loginForm');
  if (loginForm) {
    loginForm.addEventListener('submit', validateLoginForm);
  }

  // Real-time password strength
  const passwordField = document.querySelector('#id_password1');
  if (passwordField) {
    passwordField.addEventListener('input', showPasswordStrength);
  }

  // Confirm password: show ✓ live, but only show ✗ on blur
  const confirmPasswordField = document.querySelector('#id_password2');
  if (confirmPasswordField) {
    confirmPasswordField.addEventListener('input', checkPasswordMatchLive);
    confirmPasswordField.addEventListener('blur', checkPasswordMatchStrict);
  }

  // Real-time email validation
  const emailField = document.querySelector('#id_email');
  if (emailField) {
    emailField.addEventListener('blur', validateEmail);
  }
}

function validateRegisterForm(e) {
  const username = document.querySelector('#id_username');
  const email = document.querySelector('#id_email');
  const password1 = document.querySelector('#id_password1');
  const password2 = document.querySelector('#id_password2');
  let valid = true;

  clearErrors();

  if (!username || !username.value.trim()) {
    showError(username, 'Username is required');
    valid = false;
  }

  if (!email || !isValidEmail(email.value)) {
    showError(email, 'Please enter a valid email address');
    valid = false;
  }

  if (!password1 || password1.value.length < 8) {
    showError(password1, 'Password must be at least 8 characters');
    valid = false;
  }

  if (!password2 || password1.value !== password2.value) {
    showError(password2, 'Passwords do not match');
    valid = false;
  }

  if (!valid) e.preventDefault();
}

function validateProviderForm(e) {
  validateRegisterForm(e);
  const phone = document.querySelector('#id_phone');
  const experience = document.querySelector('#id_experience');

  if (phone && !isValidPhone(phone.value)) {
    showError(phone, 'Please enter a valid phone number');
    e.preventDefault();
  }

  if (experience && (parseInt(experience.value) < 0 || parseInt(experience.value) > 50)) {
    showError(experience, 'Experience must be between 0 and 50 years');
    e.preventDefault();
  }
}

function validateLoginForm(e) {
  const username = document.querySelector('#id_username');
  const password = document.querySelector('#id_password');
  let valid = true;
  clearErrors();

  if (!username || !username.value.trim()) {
    showError(username, 'Username is required');
    valid = false;
  }

  if (!password || !password.value.trim()) {
    showError(password, 'Password is required');
    valid = false;
  }

  if (!valid) e.preventDefault();
}

function showPasswordStrength(e) {
  const val = e.target.value;
  let strength = 0;
  if (val.length >= 8) strength++;
  if (/[A-Z]/.test(val)) strength++;
  if (/[0-9]/.test(val)) strength++;
  if (/[^A-Za-z0-9]/.test(val)) strength++;

  let indicator = document.querySelector('#passwordStrength');
  if (!indicator) {
    indicator = document.createElement('div');
    indicator.id = 'passwordStrength';
    indicator.style.marginTop = '6px';
    e.target.parentNode.appendChild(indicator);
  }

  const levels = ['', '🔴 Weak', '🟠 Fair', '🟡 Good', '🟢 Strong'];
  const colors = ['', '#ef4444', '#f59e0b', '#eab308', '#10b981'];
  indicator.textContent = levels[strength] || '';
  indicator.style.color = colors[strength] || '';
  indicator.style.fontSize = '0.8rem';
}

function checkPasswordMatchLive(e) {
  // Only show positive feedback (✓) while typing — no red error mid-type
  const password1 = document.querySelector('#id_password1');
  if (!password1) return;
  const match = password1.value === e.target.value;

  let hint = document.querySelector('#passwordMatchHint');
  if (!hint) {
    hint = document.createElement('small');
    hint.id = 'passwordMatchHint';
    hint.style.fontSize = '0.8rem';
    e.target.parentNode.appendChild(hint);
  }

  if (match && e.target.value.length > 0) {
    e.target.style.borderColor = 'var(--success)';
    hint.textContent = '✓ Passwords match';
    hint.style.color = 'var(--success)';
  } else {
    // Hide the error while still typing — just reset style
    e.target.style.borderColor = '';
    hint.textContent = '';
  }
}

function checkPasswordMatchStrict(e) {
  // Show ✗ only when user leaves the confirm-password field
  const password1 = document.querySelector('#id_password1');
  if (!password1) return;
  const match = password1.value === e.target.value;

  let hint = document.querySelector('#passwordMatchHint');
  if (!hint) {
    hint = document.createElement('small');
    hint.id = 'passwordMatchHint';
    hint.style.fontSize = '0.8rem';
    e.target.parentNode.appendChild(hint);
  }

  if (e.target.value.length === 0) return; // don't nag on empty field

  e.target.style.borderColor = match ? 'var(--success)' : 'var(--danger)';
  hint.textContent = match ? '✓ Passwords match' : '✗ Passwords do not match';
  hint.style.color = match ? 'var(--success)' : 'var(--danger)';
}

function validateEmail(e) {
  if (e.target.value && !isValidEmail(e.target.value)) {
    showError(e.target, 'Invalid email format');
  } else {
    clearError(e.target);
  }
}

// ─── Date Validation ──────────────────────────────────────────────
function initDateValidation() {
  const dateField = document.querySelector('#id_date');
  if (dateField) {
    const today = new Date().toISOString().split('T')[0];
    dateField.setAttribute('min', today);
    dateField.addEventListener('change', () => {
      if (dateField.value < today) {
        showError(dateField, 'Cannot select past dates');
      } else {
        clearError(dateField);
      }
    });
  }
}

// ─── Helpers ──────────────────────────────────────────────────────
function isValidEmail(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

function isValidPhone(phone) {
  return /^[\d\s\+\-\(\)]{7,15}$/.test(phone);
}

function showError(el, msg) {
  if (!el) return;
  el.style.borderColor = 'var(--danger)';
  let errEl = el.parentNode.querySelector('.js-error');
  if (!errEl) {
    errEl = document.createElement('small');
    errEl.className = 'js-error invalid-feedback';
    errEl.style.display = 'block';
    el.parentNode.appendChild(errEl);
  }
  errEl.textContent = msg;
}

function clearError(el) {
  if (!el) return;
  el.style.borderColor = '';
  const errEl = el.parentNode.querySelector('.js-error');
  if (errEl) errEl.remove();
}

function clearErrors() {
  document.querySelectorAll('.js-error').forEach(e => e.remove());
  document.querySelectorAll('.form-control').forEach(el => {
    el.style.borderColor = '';
  });
}

// ─── Confirm dialogs ───────────────────────────────────────────────
function confirmAction(message) {
  return confirm(message);
}

// Expose to HTML
window.confirmAction = confirmAction;

// ─── Auto-submit Filters ───────────────────────────────────────────
function initAutoSubmitFilters() {
  document.querySelectorAll('form.search-bar select').forEach(select => {
    select.addEventListener('change', function () {
      this.closest('form').submit();
    });
  });
}

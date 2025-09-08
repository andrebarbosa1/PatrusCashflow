// Custom JavaScript for Patrus Transportes System

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            const alertInstance = new bootstrap.Alert(alert);
            alertInstance.close();
        }, 5000);
    });

    // Form validation enhancements
    const forms = document.querySelectorAll('form');
    forms.forEach(function(form) {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        });
    });

    // Format currency inputs
    const currencyInputs = document.querySelectorAll('input[type="number"][step="0.01"]');
    currencyInputs.forEach(function(input) {
        input.addEventListener('blur', function() {
            if (this.value) {
                this.value = parseFloat(this.value).toFixed(2);
            }
        });
    });

    // Vehicle plate formatting
    const plateInputs = document.querySelectorAll('input[name="vehicle_plate"]');
    plateInputs.forEach(function(input) {
        input.addEventListener('input', function() {
            let value = this.value.toUpperCase().replace(/[^A-Z0-9]/g, '');
            if (value.length > 7) {
                value = value.substring(0, 7);
            }
            if (value.length >= 4) {
                value = value.substring(0, 3) + '-' + value.substring(3);
            }
            this.value = value;
        });
    });

    // Confirmation dialogs for delete actions
    const deleteButtons = document.querySelectorAll('[data-confirm-delete]');
    deleteButtons.forEach(function(button) {
        button.addEventListener('click', function(event) {
            const message = this.getAttribute('data-confirm-delete') || 'Tem certeza que deseja excluir este item?';
            if (!confirm(message)) {
                event.preventDefault();
            }
        });
    });

    // Auto-save draft functionality for forms
    const formInputs = document.querySelectorAll('form input, form select, form textarea');
    formInputs.forEach(function(input) {
        input.addEventListener('input', function() {
            const formId = this.closest('form').id;
            if (formId) {
                const draftKey = 'draft_' + formId;
                const formData = new FormData(this.closest('form'));
                const draftData = {};
                for (let [key, value] of formData.entries()) {
                    draftData[key] = value;
                }
                localStorage.setItem(draftKey, JSON.stringify(draftData));
            }
        });
    });

    // Load draft data
    const formsWithDrafts = document.querySelectorAll('form[id]');
    formsWithDrafts.forEach(function(form) {
        const draftKey = 'draft_' + form.id;
        const draftData = localStorage.getItem(draftKey);
        if (draftData) {
            try {
                const data = JSON.parse(draftData);
                Object.keys(data).forEach(function(key) {
                    const input = form.querySelector(`[name="${key}"]`);
                    if (input && !input.value) {
                        input.value = data[key];
                    }
                });
            } catch (e) {
                console.log('Error loading draft data:', e);
            }
        }
    });

    // Clear draft data on successful form submission
    formsWithDrafts.forEach(function(form) {
        form.addEventListener('submit', function() {
            const draftKey = 'draft_' + form.id;
            localStorage.removeItem(draftKey);
        });
    });

    // Responsive table enhancements
    const tables = document.querySelectorAll('.table-responsive table');
    tables.forEach(function(table) {
        if (table.scrollWidth > table.clientWidth) {
            table.classList.add('table-scroll-indicator');
        }
    });

    // Dynamic category selection based on transaction type
    const typeSelect = document.querySelector('select[name="transaction_type"]');
    const categorySelect = document.querySelector('select[name="category_id"]');
    
    if (typeSelect && categorySelect) {
        typeSelect.addEventListener('change', function() {
            // This could be enhanced to filter categories based on transaction type
            // For now, we'll just ensure all options are visible
        });
    }

    // Financial calculations helper
    window.formatCurrency = function(value) {
        return new Intl.NumberFormat('pt-BR', {
            style: 'currency',
            currency: 'BRL'
        }).format(value);
    };

    // Date range validation
    const dateFromInputs = document.querySelectorAll('input[name="date_from"]');
    const dateToInputs = document.querySelectorAll('input[name="date_to"]');
    
    dateFromInputs.forEach(function(fromInput) {
        const toInput = document.querySelector('input[name="date_to"]');
        if (toInput) {
            fromInput.addEventListener('change', function() {
                if (this.value && toInput.value && this.value > toInput.value) {
                    toInput.value = this.value;
                }
                toInput.min = this.value;
            });
        }
    });

    dateToInputs.forEach(function(toInput) {
        const fromInput = document.querySelector('input[name="date_from"]');
        if (fromInput) {
            toInput.addEventListener('change', function() {
                if (this.value && fromInput.value && this.value < fromInput.value) {
                    fromInput.value = this.value;
                }
                fromInput.max = this.value;
            });
        }
    });
});

// Global utility functions
window.PatrusUtils = {
    // Show loading state on forms
    showLoading: function(element) {
        element.classList.add('loading');
        const submitButton = element.querySelector('button[type="submit"]');
        if (submitButton) {
            submitButton.disabled = true;
            submitButton.innerHTML = '<i class="fas fa-spinner fa-spin me-1"></i>Processando...';
        }
    },

    // Hide loading state
    hideLoading: function(element) {
        element.classList.remove('loading');
        const submitButton = element.querySelector('button[type="submit"]');
        if (submitButton) {
            submitButton.disabled = false;
            submitButton.innerHTML = submitButton.getAttribute('data-original-text') || 'Salvar';
        }
    },

    // Show notification
    showNotification: function(message, type = 'info') {
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
        alertDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        const container = document.querySelector('.container');
        if (container) {
            container.insertBefore(alertDiv, container.firstChild);
            
            // Auto-dismiss after 5 seconds
            setTimeout(() => {
                const alert = new bootstrap.Alert(alertDiv);
                alert.close();
            }, 5000);
        }
    },

    // Validate Brazilian plate format
    validatePlate: function(plate) {
        const plateRegex = /^[A-Z]{3}-\d{4}$/;
        return plateRegex.test(plate);
    },

    // Format money values
    formatMoney: function(value) {
        return new Intl.NumberFormat('pt-BR', {
            style: 'currency',
            currency: 'BRL',
            minimumFractionDigits: 2
        }).format(value);
    }
};

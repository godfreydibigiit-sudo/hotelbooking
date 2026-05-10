// static/admin/js/custom_admin.js

(function($) {
    'use strict';

    $(document).ready(function() {
        // Initialize tooltips
        $('[data-toggle="tooltip"]').tooltip();
        
        // Add animation to dashboard cards
        $('.small-box').each(function(index) {
            $(this).css('animation', `fadeInUp 0.5s ease ${index * 0.1}s both`);
        });

        // Custom confirmation for delete actions
        $('.deletelink').on('click', function(e) {
            if (!confirm('Are you sure you want to delete this item? This action cannot be undone.')) {
                e.preventDefault();
            }
        });

        // Add loading spinner to form submissions
        $('form').on('submit', function() {
            const submitBtn = $(this).find('input[type="submit"], button[type="submit"]');
            if (submitBtn.length) {
                submitBtn.prop('disabled', true);
                submitBtn.html('<span class="spinner-border spinner-border-sm mr-2"></span> Processing...');
            }
        });

        // Enhance select2 dropdowns
        if ($.fn.select2) {
            $('.select2').select2({
                theme: 'bootstrap4',
                width: '100%'
            });
        }

        // Add character counter to textareas
        $('textarea[data-maxlength]').each(function() {
            const maxlength = $(this).data('maxlength');
            const counter = $('<div class="char-counter text-muted small mt-1"></div>');
            $(this).after(counter);
            
            $(this).on('input', function() {
                const remaining = maxlength - $(this).val().length;
                counter.text(`${remaining} characters remaining`);
                
                if (remaining < 50) {
                    counter.css('color', '#F59E0B');
                } else if (remaining < 0) {
                    counter.css('color', '#EF4444');
                    $(this).val($(this).val().substring(0, maxlength));
                } else {
                    counter.css('color', '#6B7280');
                }
            }).trigger('input');
        });

        // Auto-refresh dashboard data (optional)
        if (window.location.pathname.includes('dashboard')) {
            setInterval(function() {
                if (!document.querySelector('.modal.show')) {
                    location.reload();
                }
            }, 300000); // Refresh every 5 minutes
        }

        // Keyboard shortcuts
        $(document).on('keydown', function(e) {
            // Ctrl/Cmd + S to save form
            if ((e.ctrlKey || e.metaKey) && e.key === 's') {
                e.preventDefault();
                $('form').submit();
            }
            
            // Ctrl/Cmd + F to focus search
            if ((e.ctrlKey || e.metaKey) && e.key === 'f') {
                e.preventDefault();
                $('#nav-search').focus();
            }
            
            // Esc to close modals
            if (e.key === 'Escape') {
                $('.modal').modal('hide');
            }
        });

        // Smooth scroll to top
        $('.back-to-top').on('click', function() {
            $('html, body').animate({ scrollTop: 0 }, 500);
        });

        // Add animation to progress bars
        $('.progress-bar').each(function() {
            const width = $(this).data('width');
            $(this).css('width', width + '%').attr('aria-valuenow', width);
        });

        // Dynamic field dependencies
        $('[data-depends]').each(function() {
            const dependsOn = $(this).data('depends');
            const dependsValue = $(this).data('depends-value');
            
            function toggleField() {
                const parentValue = $(`#${dependsOn}`).val();
                if (parentValue === dependsValue) {
                    $(this).closest('.form-group').show();
                } else {
                    $(this).closest('.form-group').hide();
                }
            }
            
            $(`#${dependsOn}`).on('change', toggleField.bind(this));
            toggleField.call(this);
        });

        // Date range picker
        if ($.fn.daterangepicker) {
            $('.date-range').daterangepicker({
                autoUpdateInput: false,
                locale: {
                    cancelLabel: 'Clear'
                }
            });

            $('.date-range').on('apply.daterangepicker', function(ev, picker) {
                $(this).val(picker.startDate.format('MM/DD/YYYY') + ' - ' + picker.endDate.format('MM/DD/YYYY'));
            });

            $('.date-range').on('cancel.daterangepicker', function(ev, picker) {
                $(this).val('');
            });
        }
    });

    // Custom chart initialization (if Chart.js is included)
    if (typeof Chart !== 'undefined') {
        // Example: Create revenue chart on dashboard
        if (document.getElementById('revenueChart')) {
            new Chart(document.getElementById('revenueChart'), {
                type: 'line',
                data: {
                    labels: ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'],
                    datasets: [{
                        label: 'Revenue',
                        data: [1200000, 1900000, 1500000, 2200000, 1800000, 2500000],
                        borderColor: '#008080',
                        backgroundColor: 'rgba(0, 128, 128, 0.1)',
                        tension: 0.4,
                        fill: true
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { display: false }
                    }
                }
            });
        }
    }

})(django.jQuery);
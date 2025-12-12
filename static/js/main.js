// main.js – general helpers and theme management

document.addEventListener('DOMContentLoaded', function() {
    // Dark mode toggle functionality
    const themeToggle = document.getElementById('theme-toggle');
    if (themeToggle) {
        const html = document.documentElement;
        const icon = themeToggle.querySelector('i');
        const text = themeToggle.querySelector('span');
        
        // Check for saved theme preference or use system preference
        const savedTheme = localStorage.getItem('theme') || 
            (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
        
        // Apply the saved theme
        if (savedTheme === 'dark') {
            html.classList.add('dark');
            if (icon) {
                icon.classList.remove('fa-moon');
                icon.classList.add('fa-sun');
            }
            if (text) text.textContent = 'Light Mode';
        } else {
            html.classList.remove('dark');
            if (icon) {
                icon.classList.remove('fa-sun');
                icon.classList.add('fa-moon');
            }
            if (text) text.textContent = 'Dark Mode';
        }
        
        // Toggle theme on button click
        themeToggle.addEventListener('click', function() {
            html.classList.toggle('dark');
            
            // Update icon and text
            if (html.classList.contains('dark')) {
                if (icon) {
                    icon.classList.remove('fa-moon');
                    icon.classList.add('fa-sun');
                }
                if (text) text.textContent = 'Light Mode';
                localStorage.setItem('theme', 'dark');
            } else {
                if (icon) {
                    icon.classList.remove('fa-sun');
                    icon.classList.add('fa-moon');
                }
                if (text) text.textContent = 'Dark Mode';
                localStorage.setItem('theme', 'light');
            }
        });
    }
    
    // Initialize Bootstrap components
    initializeBootstrapComponents();
    
    // Auto-dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(alert => {
        setTimeout(() => {
            if (typeof bootstrap !== 'undefined' && bootstrap.Alert) {
                const bsAlert = new bootstrap.Alert(alert);
                bsAlert.close();
            }
        }, 5000);
    });
});

// Initialize Bootstrap components
function initializeBootstrapComponents() {
    // Tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        if (bootstrap && bootstrap.Tooltip) {
            return new bootstrap.Tooltip(tooltipTriggerEl);
        }
    });
    
    // Popovers
    const popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'));
    popoverTriggerList.map(function (popoverTriggerEl) {
        if (bootstrap && bootstrap.Popover) {
            return new bootstrap.Popover(popoverTriggerEl);
        }
    });
}

// Simple count-up animation
function animateCountUp(elementId, target, decimals = 2, duration = 800) {
    const el = document.getElementById(elementId);
    if (!el) return;
    const start = 0;
    const startTime = performance.now();

    function tick(now) {
        const elapsed = now - startTime;
        const progress = Math.min(elapsed / duration, 1);
        const value = start + (target - start) * progress;
        el.textContent = value.toFixed(decimals);
        if (progress < 1) requestAnimationFrame(tick);
    }

    requestAnimationFrame(tick);
}

<script>
// Add loading state when clicking tabs
document.addEventListener('DOMContentLoaded', function() {
    const tabs = document.querySelectorAll('.status-tab');
    
    tabs.forEach(tab => {
        tab.addEventListener('click', function() {
            // Add loading state
            this.classList.add('loading');
            
            // Remove loading state after navigation
            setTimeout(() => {
                this.classList.remove('loading');
            }, 1000);
        });
    });

    // Debug: Log current status to console
    console.log('Current status:', '{{ current_status }}');
    console.log('All tabs:', document.querySelectorAll('.status-tab'));
    console.log('Active tab:', document.querySelector('.status-tab.active'));
});
</script>

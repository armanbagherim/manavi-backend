<script>
// Add loading state when clicking tabs
document.addEventListener('DOMContentLoaded', function() {
    const tabs = document.querySelectorAll('.post-status-tab');
    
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
    console.log('Current post status:', '{{ current_status }}');
    console.log('All post tabs:', document.querySelectorAll('.post-status-tab'));
    console.log('Active post tab:', document.querySelector('.post-status-tab.active'));
});
</script>

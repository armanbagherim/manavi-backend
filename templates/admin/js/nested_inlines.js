<script>
// Nested Inlines JavaScript for Unfold Admin - Subtle Integration

document.addEventListener('DOMContentLoaded', function() {
    // Initialize nested inlines with subtle styling
    initializeNestedInlines();
    
    // Add event listeners for dynamic content
    document.addEventListener('click', function(e) {
        if (e.target.classList.contains('add-row') || e.target.closest('.add-row')) {
            setTimeout(initializeNestedInlines, 100);
        }
    });
    
    // Retry initialization after a short delay to ensure all content is loaded
    setTimeout(initializeNestedInlines, 500);
    
    // Add click listener for tab switching
    document.addEventListener('click', function(e) {
        if (e.target.matches('a[x-on\\:click*="activeTab"]')) {
            const clickAttr = e.target.getAttribute('x-on:click');
            const tabMatch = clickAttr.match(/activeTab = '([^']+)'/);
            if (tabMatch) {
                const activeTab = tabMatch[1];
                
                // Show/hide inlines based on active tab
                document.querySelectorAll('.tab-controlled-inline').forEach(function(group) {
                    const tabName = group.getAttribute('data-tab-name');
                    if (tabName === activeTab) {
                        group.style.display = 'block';
                        
                        // Ensure nested inlines inside this group are also visible
                        const nestedInlines = group.querySelectorAll('.djn-group-nested');
                        nestedInlines.forEach(function(nested) {
                            nested.style.display = 'block';
                        });
                    } else {
                        group.style.display = 'none';
                    }
                });
            }
        }
    });
});

function initializeNestedInlines() {
    // Add subtle visual indicators for nested levels
    addNestedLevelIndicators();
    
    // Handle tab functionality for nested inlines
    handleNestedInlineTabs();
}

function addNestedLevelIndicators() {
    // Add subtle visual indicators for different nesting levels
    const inlineGroups = document.querySelectorAll('.inline-group');
    
    inlineGroups.forEach(function(group, index) {
        // Only add indicators if they don't already exist
        if (!group.querySelector('.nested-level-indicator')) {
            const levelIndicator = document.createElement('div');
            levelIndicator.className = 'nested-level-indicator';
            
            group.style.position = 'relative';
            group.appendChild(levelIndicator);
        }
    });
}



function handleNestedInlineTabs() {
    // Find all nested inline groups
    const inlineGroups = document.querySelectorAll('.inline-group[data-inline-type="stacked"]');
    
    inlineGroups.forEach(function(group) {
        const h2 = group.querySelector('h2');
        
        if (h2) {
            const headerText = h2.textContent.trim();
            
            // Skip nested inlines (they should inherit from parent)
            if (group.closest('.djn-group-nested')) {
                return;
            }
            
            // Convert to singular form to match Unfold's naming convention
            let tabName = headerText.toLowerCase().replace(/\s+/g, '-');
            
            // Convert Persian plural to singular forms
            if (tabName === 'فصول') {
                tabName = 'فصل'; // Chapters -> Chapter
            } else if (tabName === 'تخفیف‌ها') {
                tabName = 'تخفیف'; // Discounts -> Discount
            } else if (tabName.endsWith('ها')) {
                // General rule: remove 'ها' suffix for Persian plurals
                tabName = tabName.replace(/ها$/, '');
            }
            
            // Hide the header
            h2.style.display = 'none';
            
            // Add a data attribute for tab identification
            group.setAttribute('data-tab-name', tabName);
            
            // Add CSS class for tab control
            group.classList.add('tab-controlled-inline');
            
            // Set initial visibility
            const currentTab = document.querySelector('a[x-on\\:click*="activeTab"].border-b')?.getAttribute('x-on:click')?.match(/activeTab = '([^']+)'/)?.[1] || 'general';
            if (currentTab === tabName) {
                group.style.display = 'block';
            } else {
                group.style.display = 'none';
            }
        }
    });
}

// Export functions for potential external use
window.NestedInlines = {
    initialize: initializeNestedInlines,
    addIndicators: addNestedLevelIndicators,
    handleTabs: handleNestedInlineTabs
};
</script> 
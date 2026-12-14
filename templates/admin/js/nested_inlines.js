<script>
// Nested Inlines JavaScript for Unfold Admin - Subtle Integration

document.addEventListener('DOMContentLoaded', function() {
    let draggedInline = null;
    // Initialize nested inlines with subtle styling
    initializeNestedInlines();
    
    // Add event listeners for dynamic content
    document.addEventListener('click', function(e) {
        const chapterToggle = e.target.closest('.chapter-collapse-toggle');
        if (chapterToggle) {
            const chapter = chapterToggle.closest('.djn-tbody');
            const collapsed = chapter.classList.toggle('chapter-collapsed');
            chapterToggle.setAttribute('aria-expanded', String(!collapsed));
            chapterToggle.setAttribute('aria-label', collapsed ? 'باز کردن قسمت‌های فصل' : 'بستن قسمت‌های فصل');
            chapterToggle.textContent = collapsed ? '›' : '⌄';
        }
        if (e.target.classList.contains('add-row') || e.target.closest('.add-row')) {
            setTimeout(initializeNestedInlines, 100);
        }
    });
    document.addEventListener('dragstart', function(e) {
        const handle = e.target.closest('[data-inline-drag-handle]');
        if (!handle) {
            if (e.target.closest('#chapters-group .sortable-inline')) e.preventDefault();
            return;
        }
        draggedInline = handle.closest('.djn-tbody.djn-item');
        if (!draggedInline) return;
        e.dataTransfer.effectAllowed = 'move';
        e.dataTransfer.setData('text/plain', draggedInline.id);
        draggedInline.classList.add('inline-dragging');
    });
    document.addEventListener('dragover', function(e) {
        const target = e.target.closest('#chapters-group .djn-tbody.djn-item');
        if (draggedInline && target && target !== draggedInline && target.parentElement === draggedInline.parentElement && !isBlankTemplateRow(target)) {
            e.preventDefault();
        }
    });
    document.addEventListener('drop', function(e) {
        const target = e.target.closest('#chapters-group .djn-tbody.djn-item');
        if (!draggedInline || !target || target === draggedInline || target.parentElement !== draggedInline.parentElement) return;
        e.preventDefault();
        const bounds = target.getBoundingClientRect();
        target.parentElement.insertBefore(draggedInline, e.clientY > bounds.top + bounds.height / 2 ? target.nextElementSibling : target);
        updateInlinePriorities(target.parentElement);
    });
    document.addEventListener('dragend', function() {
        document.querySelectorAll('.inline-dragging').forEach(row => row.classList.remove('inline-dragging'));
        draggedInline = null;
    });
    document.addEventListener('input', function(e) {
        if (e.target.matches('[data-episode-search]')) updateEpisodeFilters(e.target.closest('#chapters-group'));
        if (e.target.closest('#chapters-group')) updateChapterOverview(e.target.closest('#chapters-group'));
    });
    document.addEventListener('change', function(e) {
        if (e.target.matches('[data-episode-active], [data-episode-download]')) updateEpisodeFilters(e.target.closest('#chapters-group'));
        if (e.target.closest('#chapters-group')) updateChapterOverview(e.target.closest('#chapters-group'));
    });
    document.addEventListener('change', function(e) {
        if (e.target.matches('.episode-row-select')) {
            e.target.closest('.djn-tbody').classList.toggle('episode-selected', e.target.checked);
            updateSelectionCount(e.target.closest('#chapters-group'));
        }
        if (e.target.matches('[data-select-all]')) {
            groupRows(e.target.closest('#chapters-group')).forEach(function(row) {
                const select = row.querySelector('.episode-row-select');
                if (select) {
                    select.checked = e.target.checked;
                    row.classList.toggle('episode-selected', e.target.checked);
                }
            });
            updateSelectionCount(e.target.closest('#chapters-group'));
        }
    });
    document.addEventListener('click', function(e) {
        const apply = e.target.closest('[data-bulk-apply]');
        if (!apply) return;
        const group = apply.closest('#chapters-group');
        const operation = group.querySelector('[data-bulk-action-select]').value;
        if (!operation) return;
        const fieldName = operation.startsWith('download') ? 'is_downloadable' : 'is_active';
        const checked = operation.endsWith('on');
        groupRows(group).forEach(function(row) {
            const selected = row.querySelector('.episode-row-select');
            const field = row.querySelector('.field-' + fieldName + ' input[type="checkbox"]');
            if (selected && selected.checked && field && field.checked !== checked) field.click();
        });
    });
    
    // Retry initialization after a short delay to ensure all content is loaded
    setTimeout(initializeNestedInlines, 500);
    
});

function initializeNestedInlines() {
    // Add subtle visual indicators for nested levels
    addNestedLevelIndicators();
    initializeCourseChapters();
}

function initializeCourseChapters() {
    const group = document.getElementById('chapters-group');
    if (!group) return;

    if (!group.querySelector('.chapter-overview')) {
        const overview = document.createElement('div');
        overview.className = 'chapter-overview';
        overview.innerHTML = '<div><span>تعداد فصل‌ها</span><strong data-stat-chapters></strong></div><div><span>تعداد قسمت‌ها</span><strong data-stat-episodes></strong></div><div><span>مدت زمان کل</span><strong data-stat-duration></strong></div><div><span>قسمت‌های فعال</span><strong data-stat-active></strong></div>';
        group.insertBefore(overview, group.firstChild);
    }

    group.querySelectorAll('.djn-group-root > .tabular > .djn-fieldset > .admin-inline-datagrid-scroll').forEach(function(scroll) {
        if (!scroll.querySelector('.chapter-episode-tools')) {
            const tools = document.createElement('div');
            tools.className = 'chapter-episode-tools';
            tools.innerHTML = '<input type="search" data-episode-search placeholder="جستجو در قسمت‌ها..." aria-label="جستجو در قسمت‌ها"><select data-episode-active aria-label="وضعیت انتشار"><option value="">همه وضعیت‌ها</option><option value="active">فعال</option><option value="inactive">غیرفعال</option></select><select data-episode-download aria-label="قابلیت دانلود"><option value="">دانلود: همه</option><option value="yes">قابل دانلود</option><option value="no">غیرقابل دانلود</option></select><label class="episode-select-all"><input type="checkbox" data-select-all> انتخاب همه</label><select data-bulk-action-select aria-label="عملیات گروهی"><option value="">عملیات گروهی</option><option value="active-on">فعال‌سازی</option><option value="active-off">غیرفعال‌سازی</option><option value="download-on">فعال‌کردن دانلود</option><option value="download-off">غیرفعال‌کردن دانلود</option></select><button type="button" data-bulk-apply>اعمال</button><span data-selection-count aria-live="polite"></span><span data-episode-count aria-live="polite"></span>';
            scroll.insertBefore(tools, scroll.firstChild);
        }
    });

    group.querySelectorAll('.djn-group-nested .djn-tbody.djn-item').forEach(function(row) {
        if (isBlankTemplateRow(row)) return;
        addInlineDragHandle(row);
        const fileInput = row.querySelector('.field-file input[type="text"]');
        if (fileInput && fileInput.value) {
            try {
                const name = decodeURIComponent(new URL(fileInput.value, window.location.href).pathname.split('/').pop());
                if (name) fileInput.title = name;
            } catch (_) {
                fileInput.title = 'فایل رسانه';
            }
        }
        const original = row.querySelector('.djn-tr .original');
        if (original && !original.querySelector('.episode-row-select')) {
            const select = document.createElement('input');
            select.type = 'checkbox';
            select.className = 'episode-row-select';
            select.setAttribute('aria-label', 'انتخاب قسمت');
            original.insertBefore(select, original.firstChild);
        }
    });

    group.querySelectorAll('.djn-group-root > .tabular > .djn-fieldset > .admin-inline-datagrid-scroll > .djn-table > .djn-tbody.djn-item.djn-has-inlines').forEach(function(chapter) {
        if (!isBlankTemplateRow(chapter)) addInlineDragHandle(chapter);
        const title = chapter.querySelector('.field-title');
        if (!title || title.querySelector('.chapter-collapse-toggle')) return;

        const toggle = document.createElement('button');
        toggle.type = 'button';
        toggle.className = 'chapter-collapse-toggle';
        toggle.setAttribute('aria-expanded', 'false');
        toggle.setAttribute('aria-label', 'باز کردن قسمت‌های فصل');
        toggle.textContent = '›';
        chapter.classList.add('chapter-collapsed');
        title.insertBefore(toggle, title.firstChild);
    });

    updateEpisodeFilters(group);
    updateChapterOverview(group);
}

function addInlineDragHandle(row) {
    const cell = row.querySelector('.djn-tr .original');
    if (!cell || cell.querySelector('[data-inline-drag-handle]')) return;
    row.classList.add('sortable-inline');
    row.draggable = true;
    const handle = document.createElement('button');
    handle.type = 'button';
    handle.className = 'inline-drag-handle';
    handle.dataset.inlineDragHandle = '';
    handle.setAttribute('aria-label', 'جابجایی برای تغییر ترتیب');
    handle.title = 'برای تغییر ترتیب بکشید';
    handle.textContent = '⠿';
    cell.insertBefore(handle, cell.firstChild);
}

function updateInlinePriorities(tableBody) {
    Array.from(tableBody.querySelectorAll(':scope > .djn-tbody.djn-item'))
        .filter(row => !isBlankTemplateRow(row))
        .forEach((row, index) => {
            const priority = row.querySelector('input[name$="-priority"]');
            if (priority) priority.value = index;
        });
}

function updateChapterOverview(group) {
    if (!group) return;
    const episodes = groupRows(group);
    const chapters = Array.from(group.querySelectorAll('.djn-group-root > .tabular > .djn-fieldset > .admin-inline-datagrid-scroll > .djn-table > .djn-tbody.djn-item.djn-has-inlines'))
        .filter(function(row) { return !isBlankTemplateRow(row); }).length;
    const active = episodes.filter(function(row) {
        const checkbox = row.querySelector('.field-is_active input[type="checkbox"]');
        return checkbox && checkbox.checked;
    });
    const minutes = active.reduce(function(total, row) {
        return total + (parseInt(row.querySelector('.field-estimated_time input')?.value, 10) || 0);
    }, 0);
    const number = new Intl.NumberFormat('fa-IR');
    const stats = {
        '[data-stat-chapters]': number.format(chapters),
        '[data-stat-episodes]': number.format(episodes.length),
        '[data-stat-duration]': number.format(Math.floor(minutes / 60)) + ' ساعت و ' + number.format(minutes % 60) + ' دقیقه',
        '[data-stat-active]': number.format(active.length)
    };
    Object.keys(stats).forEach(function(selector) {
        const element = group.querySelector(selector);
        if (element) element.textContent = stats[selector];
    });
}

function updateSelectionCount(group) {
    if (!group) return;
    const count = group.querySelectorAll('.episode-row-select:checked').length;
    const element = group.querySelector('[data-selection-count]');
    if (element) element.textContent = count ? count + ' انتخاب' : '';
}

function groupRows(group) {
    return Array.from(group.querySelectorAll('.djn-group-nested .djn-tbody.djn-item'))
        .filter(function(row) { return !isBlankTemplateRow(row); });
}

function isBlankTemplateRow(row) {
    return row.classList.contains('empty-form')
        || row.classList.contains('djn-empty-form')
        || row.id.includes('-empty-');
}

function updateEpisodeFilters(group) {
    if (!group) return;
    const search = group.querySelector('[data-episode-search]');
    const active = group.querySelector('[data-episode-active]');
    const download = group.querySelector('[data-episode-download]');
    const rows = groupRows(group);
    const query = search ? search.value.trim().toLocaleLowerCase() : '';
    let visible = 0;

    rows.forEach(function(row) {
        const title = row.querySelector('.field-title input');
        const activeInput = row.querySelector('.field-is_active input[type="checkbox"]');
        const downloadInput = row.querySelector('.field-is_downloadable input[type="checkbox"]');
        const matches = (!query || (title && title.value.toLocaleLowerCase().includes(query)))
            && (!active || !active.value || (activeInput && activeInput.checked) === (active.value === 'active'))
            && (!download || !download.value || (downloadInput && downloadInput.checked) === (download.value === 'yes'));
        row.hidden = !matches;
        if (matches) {
            visible++;
            const chapter = row.closest('.djn-tbody.djn-has-inlines');
            if (chapter && (query || (active && active.value) || (download && download.value))) {
                chapter.classList.remove('chapter-collapsed');
                const toggle = chapter.querySelector('.chapter-collapse-toggle');
                if (toggle) {
                    toggle.setAttribute('aria-expanded', 'true');
                    toggle.setAttribute('aria-label', 'بستن قسمت‌های فصل');
                    toggle.textContent = '⌄';
                }
            }
        }
    });

    const count = group.querySelector('[data-episode-count]');
    if (count) count.textContent = visible + ' قسمت';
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



// Export functions for potential external use
window.NestedInlines = {
    initialize: initializeNestedInlines,
    addIndicators: addNestedLevelIndicators
};
</script>

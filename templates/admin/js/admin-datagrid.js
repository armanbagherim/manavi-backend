<script>
(function () {
    "use strict";

    function wrapTable(table) {
        if (!table || table.closest(".admin-datagrid-scroll, .admin-inline-datagrid-scroll")) {
            return;
        }
        if (!table.closest("#content-main, #changelist, .inline-group")) {
            return;
        }

        var wrapper = document.createElement("div");
        wrapper.className = table.classList.contains("djn-table")
            ? "admin-inline-datagrid-scroll"
            : "admin-datagrid-scroll";
        wrapper.setAttribute("tabindex", "0");
        table.parentNode.insertBefore(wrapper, table);
        wrapper.appendChild(table);
    }

    function initializeAdminDataGrids() {
        document.querySelectorAll(
            "#content-main table, #changelist table, .inline-group table"
        ).forEach(wrapTable);
    }

    document.addEventListener("DOMContentLoaded", function () {
        initializeAdminDataGrids();

        var content = document.querySelector("#content-main");
        if (content && window.MutationObserver) {
            new MutationObserver(initializeAdminDataGrids).observe(content, {
                childList: true,
                subtree: true
            });
        }
    });
})();
</script>

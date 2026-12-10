document.addEventListener("DOMContentLoaded", () => {
    // 1. Mobile sidebar toggle
    const sidebar = document.getElementById("sidebar");
    const toggleBtn = document.getElementById("sidebarToggle");
    const backdrop = document.getElementById("sidebarBackdrop");

    const closeSidebar = () => {
        if (!sidebar || !backdrop || !toggleBtn) return;
        sidebar.classList.remove("open");
        backdrop.classList.remove("open");
        toggleBtn.setAttribute("aria-expanded", "false");
    };

    if (toggleBtn && sidebar && backdrop) {
        toggleBtn.addEventListener("click", () => {
            const isOpen = sidebar.classList.toggle("open");
            backdrop.classList.toggle("open", isOpen);
            toggleBtn.setAttribute("aria-expanded", String(isOpen));
        });

        backdrop.addEventListener("click", closeSidebar);

        document.addEventListener("keydown", (event) => {
            if (event.key === "Escape") {
                closeSidebar();
            }
        });
    }

    // 2. Dismissable flash messages
    document.querySelectorAll(".alert-close").forEach((button) => {
        button.addEventListener("click", () => {
            const alertBox = button.closest(".alert");
            if (alertBox) {
                alertBox.remove();
            }
        });
    });

    // 3. Instant Light/Dark theme preview on the Mode page
    document.querySelectorAll("input[data-theme-preview]").forEach((radio) => {
        radio.addEventListener("change", () => {
            if (radio.checked) {
                document.documentElement.setAttribute(
                    "data-theme",
                    radio.getAttribute("data-theme-preview")
                );
            }
        });
    });

    // 4. Default record date to today's local date when empty
    const dateInput = document.getElementById("recordDate");
    if (dateInput && !dateInput.value) {
        const now = new Date();
        const year = now.getFullYear();
        const month = String(now.getMonth() + 1).padStart(2, "0");
        const day = String(now.getDate()).padStart(2, "0");
        dateInput.value = `${year}-${month}-${day}`;
    }

    // 5. Auto-select Custom timeframe when user picks custom dates on Analysis page
    const timeframeSelect = document.getElementById("timeframe");
    const analysisStart = document.getElementById("analysisStart");
    const analysisEnd = document.getElementById("analysisEnd");
    if (timeframeSelect && analysisStart && analysisEnd) {
        const switchToCustom = () => {
            if (analysisStart.value || analysisEnd.value) {
                timeframeSelect.value = "custom";
            }
        };
        analysisStart.addEventListener("change", switchToCustom);
        analysisEnd.addEventListener("change", switchToCustom);
    }

    // 6. Confirmation prompt for destructive actions (Delete Record)
    document.querySelectorAll("form[data-confirm]").forEach((form) => {
        form.addEventListener("submit", (event) => {
            const message = form.getAttribute("data-confirm");
            if (message && !window.confirm(message)) {
                event.preventDefault();
            }
        });
    });
});

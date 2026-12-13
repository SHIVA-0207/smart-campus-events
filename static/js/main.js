/* ==========================================================================
   Smart Campus - General Frontend Interactivity & Brand Animations
   Handles mobile menu, password preview toggle, staggered scroll reveals,
   animated stat counters, alert dismissal, and form validation
   ========================================================================== */

document.addEventListener("DOMContentLoaded", function () {
    // 1. Mobile navigation toggle
    const navToggle = document.getElementById("navToggle");
    const navLinks = document.getElementById("navLinks");
    if (navToggle && navLinks) {
        navToggle.addEventListener("click", function () {
            navLinks.classList.toggle("open");
        });
    }

    // 2. Password preview (show/hide) toggle across all login & profile portals
    const eyeOpenSvg =
        '<svg viewBox="0 0 24 24" aria-hidden="true">' +
        '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"></path>' +
        '<circle cx="12" cy="12" r="3"></circle>' +
        "</svg>";

    const eyeOffSvg =
        '<svg viewBox="0 0 24 24" aria-hidden="true">' +
        '<path d="M17.94 17.94A10.07 10.07 0 0 1 12 20c-7 0-11-8-11-8a18.45 18.45 0 0 1 5.06-5.94"></path>' +
        '<path d="M9.9 4.24A9.12 9.12 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19"></path>' +
        '<line x1="1" y1="1" x2="23" y2="23"></line>' +
        "</svg>";

    document.querySelectorAll("[data-toggle-password]").forEach(function (btn) {
        btn.innerHTML = eyeOpenSvg;
        btn.addEventListener("click", function () {
            const targetId = btn.getAttribute("data-toggle-password");
            const input = document.getElementById(targetId);
            if (!input) return;

            const isHidden = input.type === "password";
            input.type = isHidden ? "text" : "password";
            btn.innerHTML = isHidden ? eyeOffSvg : eyeOpenSvg;
            btn.setAttribute("aria-label", isHidden ? "Hide password" : "Show password");
            btn.setAttribute("aria-pressed", isHidden ? "true" : "false");
            btn.title = isHidden ? "Hide password" : "Show password";
        });
    });

    // 3. Assign automatic stagger delays to grid items for smooth big-brand cascade
    const staggerContainers = [
        ".events-grid",
        ".category-bars-grid",
        ".bento-grid",
        ".editorial-grid",
        ".stats-grid"
    ];
    staggerContainers.forEach(function (selector) {
        document.querySelectorAll(selector).forEach(function (container) {
            Array.from(container.children).forEach(function (child, idx) {
                if (child.classList.contains("reveal")) {
                    child.style.setProperty("--reveal-delay", Math.min(idx * 65, 390) + "ms");
                }
            });
        });
    });

    // 4. Smooth scroll reveal animations for cards and sections
    const revealEls = document.querySelectorAll(".reveal");
    if ("IntersectionObserver" in window && revealEls.length > 0) {
        const observer = new IntersectionObserver(
            function (entries) {
                entries.forEach(function (entry) {
                    if (entry.isIntersecting) {
                        entry.target.classList.add("is-visible");
                        observer.unobserve(entry.target);
                    }
                });
            },
            { threshold: 0.07 }
        );
        revealEls.forEach(function (el) {
            observer.observe(el);
        });
    } else {
        revealEls.forEach(function (el) {
            el.classList.add("is-visible");
        });
    }

    // 5. Animated number count-up on Bento & Dashboard stat numbers
    function animateCounter(el) {
        const target = parseInt(el.getAttribute("data-countup"), 10);
        const suffix = el.getAttribute("data-suffix") || "";
        if (isNaN(target) || target <= 0) {
            el.textContent = (isNaN(target) ? 0 : target) + suffix;
            return;
        }
        const duration = 850;
        const startTime = performance.now();
        function frame(now) {
            const elapsed = Math.min((now - startTime) / duration, 1);
            const eased = 1 - Math.pow(1 - elapsed, 3);
            const current = Math.round(eased * target);
            el.textContent = current + suffix;
            if (elapsed < 1) {
                requestAnimationFrame(frame);
            }
        }
        requestAnimationFrame(frame);
    }

    const counterEls = document.querySelectorAll("[data-countup]");
    if ("IntersectionObserver" in window && counterEls.length > 0) {
        const counterObs = new IntersectionObserver(
            function (entries) {
                entries.forEach(function (entry) {
                    if (entry.isIntersecting) {
                        animateCounter(entry.target);
                        counterObs.unobserve(entry.target);
                    }
                });
            },
            { threshold: 0.2 }
        );
        counterEls.forEach(function (el) {
            counterObs.observe(el);
        });
    } else {
        counterEls.forEach(animateCounter);
    }

    // 6. Dismissible flash alerts
    document.querySelectorAll(".alert-close").forEach(function (btn) {
        btn.addEventListener("click", function () {
            const alertBox = btn.closest(".alert");
            if (alertBox) {
                alertBox.remove();
            }
        });
    });

    // 7. Confirmation prompt for destructive or cancel actions
    document.querySelectorAll("form[data-confirm]").forEach(function (form) {
        form.addEventListener("submit", function (event) {
            const msg = form.getAttribute("data-confirm") || "Are you sure?";
            if (!window.confirm(msg)) {
                event.preventDefault();
            }
        });
    });

    // 8. Client-side matching password helper on registration & profile pages
    const passwordForm = document.querySelector("form[data-password-match]");
    if (passwordForm) {
        passwordForm.addEventListener("submit", function (event) {
            const pwdField = passwordForm.querySelector("[data-pwd-primary]");
            const confirmField = passwordForm.querySelector("[data-pwd-confirm]");
            if (pwdField && confirmField && pwdField.value) {
                if (pwdField.value.length < 6) {
                    event.preventDefault();
                    alert("Password must be at least 6 characters long.");
                    pwdField.focus();
                    return;
                }
                if (pwdField.value !== confirmField.value) {
                    event.preventDefault();
                    alert("Password and Confirm Password do not match.");
                    confirmField.focus();
                }
            }
        });
    }

    // 9. Instant table filter for participant / student tables
    const tableFilterInput = document.getElementById("clientTableSearch");
    const targetTable = document.getElementById("filterableTable");
    if (tableFilterInput && targetTable) {
        tableFilterInput.addEventListener("input", function () {
            const term = tableFilterInput.value.trim().toLowerCase();
            const rows = targetTable.querySelectorAll("tbody tr");
            rows.forEach(function (row) {
                const text = row.textContent.toLowerCase();
                row.style.display = text.includes(term) ? "" : "none";
            });
        });
    }

    // 10. Custom Branded Select Dropdowns (replaces OS native select popups)
    const chevronSvg =
        '<svg class="sc-select-chevron" viewBox="0 0 24 24" aria-hidden="true">' +
        '<polyline points="6 9 12 15 18 9"></polyline>' +
        "</svg>";
    const checkSvg =
        '<svg class="sc-check" viewBox="0 0 24 24" aria-hidden="true">' +
        '<polyline points="20 6 9 17 4 12"></polyline>' +
        "</svg>";

    function closeAllSelects(exceptWrap) {
        document.querySelectorAll(".sc-select-wrap.open").forEach(function (wrap) {
            if (wrap !== exceptWrap) {
                wrap.classList.remove("open");
                const btn = wrap.querySelector(".sc-select-trigger");
                if (btn) btn.setAttribute("aria-expanded", "false");
            }
        });
    }

    document.querySelectorAll("select").forEach(function (selectEl) {
        if (selectEl.dataset.enhanced === "true") return;
        selectEl.dataset.enhanced = "true";

        const wrap = document.createElement("div");
        wrap.className = "sc-select-wrap";
        selectEl.parentNode.insertBefore(wrap, selectEl);
        wrap.appendChild(selectEl);

        selectEl.classList.add("sc-native-select");
        selectEl.setAttribute("tabindex", "-1");

        const trigger = document.createElement("button");
        trigger.type = "button";
        trigger.className = "sc-select-trigger";
        trigger.setAttribute("aria-haspopup", "listbox");
        trigger.setAttribute("aria-expanded", "false");

        const labelSpan = document.createElement("span");
        labelSpan.className = "sc-select-label";
        trigger.appendChild(labelSpan);
        trigger.insertAdjacentHTML("beforeend", chevronSvg);

        const menu = document.createElement("ul");
        menu.className = "sc-select-menu";
        menu.setAttribute("role", "listbox");

        function syncSelectedUI() {
            const selectedOpt = selectEl.options[selectEl.selectedIndex];
            labelSpan.textContent = selectedOpt ? selectedOpt.text : "Select...";
            menu.querySelectorAll(".sc-select-option").forEach(function (li) {
                const isSel = li.dataset.value === selectEl.value;
                li.classList.toggle("selected", isSel);
                li.setAttribute("aria-selected", isSel ? "true" : "false");
            });
        }

        Array.from(selectEl.options).forEach(function (opt) {
            const li = document.createElement("li");
            li.className = "sc-select-option";
            li.setAttribute("role", "option");
            li.dataset.value = opt.value;

            const textSpan = document.createElement("span");
            textSpan.textContent = opt.text;
            li.appendChild(textSpan);
            li.insertAdjacentHTML("beforeend", checkSvg);

            li.addEventListener("click", function (e) {
                e.stopPropagation();
                selectEl.value = opt.value;
                selectEl.dispatchEvent(new Event("change", { bubbles: true }));
                syncSelectedUI();
                wrap.classList.remove("open");
                trigger.setAttribute("aria-expanded", "false");
                trigger.focus();
            });

            menu.appendChild(li);
        });

        syncSelectedUI();

        trigger.addEventListener("click", function (e) {
            e.stopPropagation();
            const willOpen = !wrap.classList.contains("open");
            closeAllSelects(wrap);
            wrap.classList.toggle("open", willOpen);
            trigger.setAttribute("aria-expanded", willOpen ? "true" : "false");
        });

        trigger.addEventListener("keydown", function (e) {
            if (e.key === "Escape") {
                wrap.classList.remove("open");
                trigger.setAttribute("aria-expanded", "false");
            } else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
                e.preventDefault();
                const delta = e.key === "ArrowDown" ? 1 : -1;
                const nextIndex = Math.max(
                    0,
                    Math.min(selectEl.options.length - 1, selectEl.selectedIndex + delta)
                );
                selectEl.selectedIndex = nextIndex;
                selectEl.dispatchEvent(new Event("change", { bubbles: true }));
                syncSelectedUI();
            }
        });

        selectEl.addEventListener("focus", function () {
            trigger.focus();
        });

        selectEl.addEventListener("invalid", function () {
            closeAllSelects(wrap);
            wrap.classList.add("open");
            trigger.setAttribute("aria-expanded", "true");
            trigger.focus();
        });

        wrap.appendChild(trigger);
        wrap.appendChild(menu);
    });

    document.addEventListener("click", function () {
        closeAllSelects(null);
    });
});

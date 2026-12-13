/* ==========================================================================
   Smart Campus - QR Code Event Check-In Desk
   Supports manual / USB QR scanner input and browser camera QR detection
   ========================================================================== */

document.addEventListener("DOMContentLoaded", function () {
    const checkinForm = document.getElementById("checkinForm");
    const regInput = document.getElementById("registrationCodeInput");
    const eventSelect = document.getElementById("eventFilterSelect");
    const resultBox = document.getElementById("checkinResult");
    const logBody = document.getElementById("recentCheckinsBody");

    const startCameraBtn = document.getElementById("startCameraBtn");
    const stopCameraBtn = document.getElementById("stopCameraBtn");
    const cameraVideo = document.getElementById("cameraPreview");
    const cameraStatus = document.getElementById("cameraStatus");

    let mediaStream = null;
    let scanTimer = null;
    let lastScannedCode = "";
    let lastScannedAt = 0;

    function showResult(payload) {
        if (!resultBox) return;
        resultBox.className = "checkin-result visible";

        let badgeClass = "alert-info";
        if (payload.ok && payload.status === "checked_in") {
            badgeClass = "alert-success";
        } else if (payload.status === "already_checked_in" || payload.status === "wrong_event") {
            badgeClass = "alert-warning";
        } else {
            badgeClass = "alert-danger";
        }

        resultBox.classList.add(badgeClass);

        let detailsHtml = "";
        if (payload.participant) {
            const p = payload.participant;
            detailsHtml = `
                <div style="margin-top: 8px; font-size: 0.9rem;">
                    <strong>Student:</strong> ${escapeHtml(p.full_name)} (${escapeHtml(p.roll_number)})<br>
                    <strong>Department:</strong> ${escapeHtml(p.department || "-")}<br>
                    <strong>Event:</strong> ${escapeHtml(p.event_title)}<br>
                    <strong>Registration ID:</strong> ${escapeHtml(p.registration_code)}
                    ${payload.checked_in_at ? `<br><strong>Check-In Time:</strong> ${escapeHtml(payload.checked_in_at)}` : ""}
                </div>
            `;
        }

        resultBox.innerHTML = `
            <strong>${escapeHtml(payload.message)}</strong>
            ${detailsHtml}
        `;
    }

    function escapeHtml(text) {
        const div = document.createElement("div");
        div.textContent = text == null ? "" : String(text);
        return div.innerHTML;
    }

    function prependCheckinRow(payload) {
        if (!logBody || !payload.participant) return;
        const emptyRow = document.getElementById("emptyCheckinRow");
        if (emptyRow) {
            emptyRow.remove();
        }
        const p = payload.participant;
        const tr = document.createElement("tr");
        tr.innerHTML = `
            <td><strong>${escapeHtml(p.registration_code)}</strong></td>
            <td>${escapeHtml(p.full_name)}</td>
            <td>${escapeHtml(p.roll_number)}</td>
            <td>${escapeHtml(p.event_title)}</td>
            <td>${escapeHtml(payload.checked_in_at || "Just now")}</td>
        `;
        logBody.prepend(tr);
    }

    async function submitCheckin(code) {
        const trimmed = (code || "").trim().toUpperCase();
        if (!trimmed) {
            showResult({ ok: false, status: "invalid", message: "Please enter or scan a Registration ID." });
            return;
        }

        try {
            const response = await fetch("/admin/api/checkin", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    registration_code: trimmed,
                    event_id: eventSelect ? eventSelect.value : ""
                })
            });
            const data = await response.json();
            showResult(data);
            if (data.ok && data.status === "checked_in") {
                prependCheckinRow(data);
                if (regInput) {
                    regInput.value = "";
                    regInput.focus();
                }
            }
        } catch (err) {
            showResult({
                ok: false,
                status: "error",
                message: "Network error while checking in. Please verify the server is running."
            });
        }
    }

    if (checkinForm) {
        checkinForm.addEventListener("submit", function (e) {
            e.preventDefault();
            submitCheckin(regInput ? regInput.value : "");
        });
    }

    // Quick Check-In buttons on Event Registrations page
    document.querySelectorAll("[data-quick-checkin]").forEach(function (btn) {
        btn.addEventListener("click", async function () {
            const code = btn.getAttribute("data-quick-checkin");
            btn.disabled = true;
            try {
                const res = await fetch("/admin/api/checkin", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ registration_code: code })
                });
                const data = await res.json();
                if (data.ok || data.status === "already_checked_in") {
                    window.location.reload();
                } else {
                    alert(data.message || "Check-in failed.");
                    btn.disabled = false;
                }
            } catch (err) {
                alert("Unable to connect to check-in service.");
                btn.disabled = false;
            }
        });
    });

    // Browser camera QR scanning using native BarcodeDetector when supported
    function stopCamera() {
        if (scanTimer) {
            clearInterval(scanTimer);
            scanTimer = null;
        }
        if (mediaStream) {
            mediaStream.getTracks().forEach((track) => track.stop());
            mediaStream = null;
        }
        if (cameraVideo) {
            cameraVideo.style.display = "none";
            cameraVideo.srcObject = null;
        }
        if (startCameraBtn) startCameraBtn.style.display = "inline-block";
        if (stopCameraBtn) stopCameraBtn.style.display = "none";
    }

    if (startCameraBtn && stopCameraBtn && cameraVideo) {
        startCameraBtn.addEventListener("click", async function () {
            if (!("BarcodeDetector" in window)) {
                if (cameraStatus) {
                    cameraStatus.textContent =
                        "Live camera QR decoding requires Chrome/Edge with BarcodeDetector support. You can enter or scan the Registration ID in the input box.";
                }
                return;
            }

            try {
                mediaStream = await navigator.mediaDevices.getUserMedia({
                    video: { facingMode: "environment" }
                });
                cameraVideo.srcObject = mediaStream;
                cameraVideo.style.display = "block";
                await cameraVideo.play();

                startCameraBtn.style.display = "none";
                stopCameraBtn.style.display = "inline-block";
                if (cameraStatus) {
                    cameraStatus.textContent = "Camera active. Hold a student's QR pass steady in front of the lens.";
                }

                const detector = new window.BarcodeDetector({ formats: ["qr_code"] });
                scanTimer = setInterval(async function () {
                    if (!mediaStream || cameraVideo.readyState < 2) return;
                    try {
                        const codes = await detector.detect(cameraVideo);
                        if (codes.length > 0) {
                            const scanned = (codes[0].rawValue || "").trim();
                            const now = Date.now();
                            if (scanned && (scanned !== lastScannedCode || now - lastScannedAt > 3000)) {
                                lastScannedCode = scanned;
                                lastScannedAt = now;
                                if (regInput) regInput.value = scanned;
                                submitCheckin(scanned);
                            }
                        }
                    } catch (scanErr) {
                        // Ignore single-frame detection errors
                    }
                }, 450);
            } catch (camErr) {
                if (cameraStatus) {
                    cameraStatus.textContent =
                        "Unable to access camera (" + camErr.message + "). Please use manual ID entry.";
                }
            }
        });

        stopCameraBtn.addEventListener("click", function () {
            stopCamera();
            if (cameraStatus) {
                cameraStatus.textContent = "Camera scanner stopped.";
            }
        });
    }
});

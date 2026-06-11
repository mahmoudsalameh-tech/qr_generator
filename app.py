import io

import segno
import streamlit as st
from PIL import Image, ImageDraw

# ── Page config must be the first Streamlit call ──────────────────────────────
st.set_page_config(
    page_title="Corporate QR Code Generator",
    page_icon="▣",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── Global CSS ────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    /* ── Base ── */
    .stApp { background-color: #F0F2F6; }
    [data-testid="stAppViewContainer"] > .main { padding-top: 1rem; }

    /* ── Hero header ── */
    .app-header {
        background: linear-gradient(135deg, #0D1B2A 0%, #1B2A4A 55%, #0F3460 100%);
        padding: 1.6rem 2rem 1.4rem;
        border-radius: 14px;
        margin-bottom: 1.5rem;
        box-shadow: 0 4px 20px rgba(15, 52, 96, 0.25);
    }
    .app-header h1 {
        color: #FFFFFF;
        margin: 0 0 0.3rem;
        font-size: 1.75rem;
        font-weight: 700;
        letter-spacing: -0.5px;
    }
    .app-header p { color: #94A3B8; margin: 0; font-size: 0.9rem; }

    /* ── Section headings ── */
    .section-label {
        font-size: 0.7rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 1.2px;
        color: #64748B;
        margin: 1.2rem 0 0.5rem;
    }

    /* ── QR preview wrapper ── */
    .preview-box {
        background: white;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 1.5rem;
        display: flex;
        justify-content: center;
        align-items: center;
        min-height: 200px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    }

    /* ── Download button ── */
    div[data-testid="stDownloadButton"] > button {
        background: linear-gradient(135deg, #0F3460, #0D1B2A) !important;
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
        padding: 0.7rem 1rem !important;
        font-weight: 600 !important;
        font-size: 0.95rem !important;
        letter-spacing: 0.3px !important;
        transition: opacity 0.2s !important;
        box-shadow: 0 3px 10px rgba(15, 52, 96, 0.3) !important;
    }
    div[data-testid="stDownloadButton"] > button:hover { opacity: 0.85 !important; }

    /* ── Info box ── */
    .placeholder-info {
        text-align: center;
        padding: 3rem 1rem;
        color: #94A3B8;
        font-size: 0.95rem;
    }
    .placeholder-info span { font-size: 2.5rem; display: block; margin-bottom: 0.75rem; }

    /* ── Metadata badge strip ── */
    .meta-strip {
        background: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 0.65rem 1rem;
        font-size: 0.8rem;
        color: #475569;
        margin-top: 0.75rem;
        display: flex;
        gap: 1.5rem;
        flex-wrap: wrap;
    }
    .meta-strip b { color: #1E293B; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ── Helper: QR generation ─────────────────────────────────────────────────────

def generate_qr_bytes(data: str, fg_color: str, bg_color: str, scale: int = 12) -> io.BytesIO:
    """Render a QR code PNG at ECC level H entirely in memory."""
    qr = segno.make(data, error="h")
    buf = io.BytesIO()
    qr.save(buf, kind="png", scale=scale, dark=fg_color, light=bg_color)
    buf.seek(0)
    return buf


def overlay_logo(qr_buf: io.BytesIO, logo_file, max_ratio: float = 0.25) -> io.BytesIO:
    """Center a rounded logo badge on the QR image, scaled to max_ratio of the QR width."""
    qr_img = Image.open(qr_buf).convert("RGBA")
    logo = Image.open(logo_file).convert("RGBA")

    # Scale logo to fit within max_ratio of the QR width
    max_px = int(qr_img.width * max_ratio)
    logo.thumbnail((max_px, max_px), Image.LANCZOS)

    # Add a white padding border around the logo before rounding
    pad = max(4, int(min(logo.size) * 0.12))
    badge_w = logo.width + 2 * pad
    badge_h = logo.height + 2 * pad

    badge = Image.new("RGBA", (badge_w, badge_h), (255, 255, 255, 255))
    badge.paste(logo, (pad, pad), logo)

    # Build a rounded-rectangle alpha mask (radius ≈ 25% of the shorter side)
    radius = int(min(badge_w, badge_h) * 0.25)
    mask = Image.new("L", (badge_w, badge_h), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, badge_w - 1, badge_h - 1], radius=radius, fill=255
    )
    badge.putalpha(mask)

    # Paste the rounded badge centered on the QR image
    pos = (
        (qr_img.width - badge_w) // 2,
        (qr_img.height - badge_h) // 2,
    )
    qr_img.paste(badge, pos, badge)

    out = io.BytesIO()
    qr_img.save(out, format="PNG")
    out.seek(0)
    return out


# ── Helper: Format converters ─────────────────────────────────────────────────

def png_buf_to_jpg(png_buf: io.BytesIO, quality: int = 95) -> io.BytesIO:
    """Convert an in-memory PNG (may have alpha) to JPEG bytes."""
    img = Image.open(png_buf).convert("RGB")  # JPEG has no alpha channel
    out = io.BytesIO()
    img.save(out, format="JPEG", quality=quality, optimize=True)
    out.seek(0)
    return out


def generate_qr_svg(data: str, fg_color: str, bg_color: str, scale: int = 10) -> io.BytesIO:
    """Render the QR code as a clean scalable SVG at ECC level H."""
    qr = segno.make(data, error="h")
    buf = io.BytesIO()
    qr.save(buf, kind="svg", scale=scale, dark=fg_color, light=bg_color)
    buf.seek(0)
    return buf


# ── Helper: Payload builders ──────────────────────────────────────────────────

def wifi_payload(ssid: str, password: str, security: str) -> str:
    sec_map = {"WPA / WPA2": "WPA", "WEP": "WEP", "Unsecured (Open)": "nopass"}
    sec = sec_map[security]
    pw = "" if security == "Unsecured (Open)" else password
    return f"WIFI:S:{ssid};T:{sec};P:{pw};;"


def vcard_payload(first: str, last: str, phone: str, email: str, company: str) -> str:
    lines = [
        "BEGIN:VCARD",
        "VERSION:3.0",
        f"N:{last};{first};;;",
        f"FN:{(first + ' ' + last).strip()}",
    ]
    if phone:
        lines.append(f"TEL;TYPE=CELL:{phone}")
    if email:
        lines.append(f"EMAIL:{email}")
    if company:
        lines.append(f"ORG:{company}")
    lines.append("END:VCARD")
    return "\r\n".join(lines)


# ── Main application ──────────────────────────────────────────────────────────

def main():
    # Hero header
    st.markdown(
        """
        <div class="app-header">
            <h1>▣ Corporate QR Code Generator</h1>
            <p>Generate secure, branded, and scannable QR codes — all processing is in-memory. No files are stored on disk.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_input, col_preview = st.columns([1, 1], gap="large")

    # ─────────────────────────────────────────────────────────────────────────
    # LEFT COLUMN — Inputs
    # ─────────────────────────────────────────────────────────────────────────
    with col_input:
        st.markdown('<p class="section-label">Content Type</p>', unsafe_allow_html=True)

        qr_type = st.radio(
            "QR Code Type",
            ["URL / Link", "Plain Text", "WiFi Network", "vCard Contact"],
            horizontal=True,
            label_visibility="collapsed",
        )

        qr_data = ""

        # ── URL ──
        if qr_type == "URL / Link":
            st.markdown('<p class="section-label">Website Address</p>', unsafe_allow_html=True)
            with st.container(border=True):
                url = st.text_input(
                    "URL",
                    placeholder="https://www.example.com",
                    label_visibility="collapsed",
                )
            qr_data = url.strip()

        # ── Plain Text ──
        elif qr_type == "Plain Text":
            st.markdown('<p class="section-label">Message or Note</p>', unsafe_allow_html=True)
            with st.container(border=True):
                text = st.text_area(
                    "Text",
                    placeholder="Enter any text, note, asset tag, or system message…",
                    height=150,
                    label_visibility="collapsed",
                )
            qr_data = text.strip()

        # ── WiFi ──
        elif qr_type == "WiFi Network":
            st.markdown('<p class="section-label">Network Credentials</p>', unsafe_allow_html=True)
            with st.container(border=True):
                ssid = st.text_input("Network Name (SSID)", placeholder="CompanyWiFi_5G")
                security = st.selectbox(
                    "Security Protocol",
                    ["WPA / WPA2", "WEP", "Unsecured (Open)"],
                )
                password = ""
                if security != "Unsecured (Open)":
                    password = st.text_input(
                        "Password",
                        type="password",
                        placeholder="Wi-Fi password",
                    )
            if ssid.strip():
                qr_data = wifi_payload(ssid.strip(), password, security)

        # ── vCard ──
        elif qr_type == "vCard Contact":
            st.markdown('<p class="section-label">Contact Details (vCard 3.0)</p>', unsafe_allow_html=True)
            with st.container(border=True):
                c1, c2 = st.columns(2)
                first = c1.text_input("First Name", placeholder="Jane")
                last = c2.text_input("Last Name", placeholder="Doe")
                phone = st.text_input("Phone", placeholder="+1 (555) 000-0000")
                email = st.text_input("Email", placeholder="jane.doe@company.com")
                company = st.text_input("Company / Organization", placeholder="Acme Corp")
            if first.strip() or last.strip():
                qr_data = vcard_payload(
                    first.strip(), last.strip(),
                    phone.strip(), email.strip(), company.strip(),
                )

        # ── Branding ──
        st.markdown('<p class="section-label">Branding & Visual Style</p>', unsafe_allow_html=True)
        with st.container(border=True):
            c_fg, c_bg = st.columns(2)
            fg_color = c_fg.color_picker("Foreground (dark)", "#000000")
            bg_color = c_bg.color_picker("Background (light)", "#FFFFFF")

            st.markdown("")
            export_fmt = st.radio(
                "Export Format",
                ["PNG", "JPG", "SVG"],
                horizontal=True,
                help=(
                    "PNG — lossless raster · JPG — compressed raster · "
                    "SVG — infinite-scale vector (logo overlay not supported)"
                ),
            )

            st.markdown("")
            logo_file = st.file_uploader(
                "Brand Logo  (PNG / JPG — optional)",
                type=["png", "jpg", "jpeg"],
                help=(
                    "Logo is auto-scaled to 25% of the QR code width and centered. "
                    "ECC Level H guarantees full scannability even with the overlay. "
                    "Not available for SVG export."
                ),
            )
            if logo_file and export_fmt == "SVG":
                st.warning("Logo embedding is not supported for SVG export. The logo will appear in PNG/JPG only.")
            elif logo_file:
                st.caption("Logo detected — will be embedded with 25% width cap.")

    # ─────────────────────────────────────────────────────────────────────────
    # RIGHT COLUMN — Live Preview & Download
    # ─────────────────────────────────────────────────────────────────────────
    with col_preview:
        st.markdown('<p class="section-label">Live Preview</p>', unsafe_allow_html=True)

        if not qr_data:
            st.markdown(
                """
                <div class="preview-box">
                    <div class="placeholder-info">
                        <span>▣</span>
                        Fill in the content fields on the left<br>to generate your QR code instantly.
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            try:
                with st.spinner("Rendering…"):
                    # Always generate PNG for the live preview
                    png_buf = generate_qr_bytes(qr_data, fg_color, bg_color, scale=12)

                    embed_logo = logo_file and export_fmt != "SVG"
                    if embed_logo:
                        logo_file.seek(0)
                        png_buf = overlay_logo(png_buf, logo_file, max_ratio=0.25)

                    png_raw = png_buf.read()
                    preview_buf = io.BytesIO(png_raw)

                    # Build the download buffer in the requested format
                    if export_fmt == "PNG":
                        download_buf = io.BytesIO(png_raw)
                        dl_mime = "image/png"
                        dl_ext = "png"
                    elif export_fmt == "JPG":
                        download_buf = png_buf_to_jpg(io.BytesIO(png_raw))
                        dl_mime = "image/jpeg"
                        dl_ext = "jpg"
                    else:  # SVG
                        download_buf = generate_qr_svg(qr_data, fg_color, bg_color)
                        dl_mime = "image/svg+xml"
                        dl_ext = "svg"

                # Show PNG preview (SVG preview not supported by st.image)
                st.image(preview_buf, use_column_width=True)

                # Metadata strip
                logo_status = f"Embedded (25% cap, ECC-H)" if embed_logo else ("N/A — SVG export" if export_fmt == "SVG" else "None")
                st.markdown(
                    f"""
                    <div class="meta-strip">
                        <span><b>Type:</b> {qr_type}</span>
                        <span><b>Format:</b> {export_fmt}</span>
                        <span><b>ECC:</b> Level H · ~30% recovery</span>
                        <span><b>Logo:</b> {logo_status}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                st.markdown("")
                st.download_button(
                    label=f"⬇  Download as {export_fmt}",
                    data=download_buf,
                    file_name=f"qr_code.{dl_ext}",
                    mime=dl_mime,
                    use_container_width=True,
                )

            except Exception as exc:
                st.error(f"QR generation failed: {exc}")


if __name__ == "__main__":
    main()

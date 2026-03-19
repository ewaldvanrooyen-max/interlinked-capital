# Interlinked Capital Website Rebrand Analysis

**Analyzed:** March 19, 2026  
**Repo:** `ewaldvanrooyen-max/interlinked-capital`  
**Target:** `/root/.openclaw/workspace/interlinked-capital-website/`

---

## 📁 Repository Structure

```
interlinked-capital-website/
├── index.html              (60KB - main website, inline CSS)
├── ic-logo.jpg             (37KB - current logo)
├── vercel.json             (Vercel deployment config)
├── README.md               (minimal)
├── tasks.md                (task list)
├── FINANCE-FLOW.md         (finance process docs)
│
├── images/                 (13 PNG files, all service/vehicle imagery)
│   ├── mlc-logo.png        (173KB - OLD MLC branding)
│   ├── mlc-logo-signature.png (390KB - email sig)
│   ├── business-card.png   (632KB)
│   ├── vehicle-subscription.png
│   ├── equipment-finance.png
│   ├── credit-assessment.png
│   ├── insurance-services.png
│   ├── aiot-integration.png
│   ├── partner-network.png
│   ├── heavy-hitters.png   (hero slide)
│   ├── harvest-titans.png  (hero slide)
│   ├── ghost-fleet.png     (hero slide)
│   └── image1.png          (9 bytes - broken/empty)
│
├── email/
│   └── SETUP.md            (MLC email config - needs update)
│
├── whatsapp/
│   ├── SETUP.md            (Twilio sandbox config)
│   └── WORKFLOW.md         (references MLC branding)
│
├── documents/
│   ├── README.md
│   ├── documents.db        (SQLite)
│   └── documents.py        (document handler)
│
├── credit-assessment/      (empty directory)
├── api/                    (empty directory)
│
└── Python Scripts (backend automation):
    ├── email-listener.py   (references mlc-website path)
    ├── email-sender.py     (mlcapital.co.za credentials)
    ├── followup-cron.py    (mlc-website path)
    ├── lead-tracker.py     (mlc-website path)
    └── whatsapp-webhook.py (mlc-website path, MLC references)
```

---

## 🎨 Brand Update Requirements

### 1. **CSS Color Variables** (index.html lines 20-26)

**Current hardcoded colors:**
```css
--primary: #0a0e17;       /* Dark navy */
--secondary: #111827;     /* Dark gray */
--accent: #3b82f6;        /* Bright blue */
--accent-glow: #60a5fa;   /* Light blue */
--success: #10b981;       /* Green */
--text: #f3f4f6;          /* Light gray */
--text-muted: #9ca3af;    /* Medium gray */
```

**Required IC brand colors:**
```css
--primary-gold: #B2752A;      /* Gold start */
--gold-end: #F2C53B;          /* Gold end */
--primary-blue: #0D5592;      /* Blue start */
--blue-end: #6CAADD;          /* Blue end */
--primary-green: #345B30;     /* Green start */
--green-end: #8CBF86;         /* Green end */
--neutral-bg: #EFF0F0;        /* Light gray background */
```

**Impact:** 50+ CSS references throughout the file use these variables directly.

---

### 2. **Logo Assets**

| Current File | Status | Replacement Needed |
|--------------|--------|-------------------|
| `ic-logo.jpg` (37KB) | Used in hero section | ✅ Replace with IC Full Logo Horizontal PNG |
| `images/mlc-logo.png` (173KB) | Referenced in code | ⚠️ Remove/archive |
| `images/mlc-logo-signature.png` (390KB) | Email signature | ✅ Replace with IC email signature |
| `images/business-card.png` (632KB) | Business card image | ✅ Replace with IC business card |

**IC Brand Assets Location:**
```
/root/.openclaw/workspace/brand/IC/Interlinked Capital/
├── Logo Files/
│   ├── Icon/Icon Circled.svg          (primary icon)
│   ├── Full Logo (Horizontal)/Full Logo.png
│   └── Full Logo (Stacked)/Full Logo.png
├── Email Signatures/                   (team-specific PNGs)
└── Business Cards/                     (team-specific PNGs)
```

---

### 3. **Favicon**

**Status:** No favicon.ico or favicon SVG found in repo  
**Action Required:** Create favicon from `Icon Circled.svg`

---

### 4. **Email Signature Templates**

**Location:** `email/SETUP.md`  
**Current:** References `info@mlcapital.co.za` and MLC branding  
**Required:** Update to IC email signatures from brand folder

---

### 5. **Hardcoded Brand References**

#### In `index.html`:
- Line 111: Logo color `#3b82f6` (blue accent)
- Line 507: Footer logo `#3b82f6`
- Line 629: CTA button gradient `#10b981` → `#059669` (green)
- Lines 810-834: Multiple `#10b981` green references in comparison table

#### In Python Scripts:
```
email-listener.py:     Line 31: 'mlcfinance.co.za': 'MLC'
whatsapp-webhook.py:   Line 45: 'mlcfinance.co.za': 'MLC'
email/SETUP.md:        User: info@mlcapital.co.za
whatsapp/WORKFLOW.md:  References MLC throughout
```

#### In Path References:
```
email-listener.py:     DB_PATH = "/root/.openclaw/workspace/mlc-website/leads.db"
followup-cron.py:      DB_PATH = "/root/.openclaw/workspace/mlc-website/leads.db"
lead-tracker.py:       DB_PATH = "/root/.openclaw/workspace/mlc-website/leads.db"
whatsapp-webhook.py:   DB_PATH = "/root/.openclaw/workspace/mlc-website/leads.db"
```

---

## 📋 Rebrand Implementation Plan

### Phase 1: Visual Assets (Low Risk)
1. Replace `ic-logo.jpg` with IC Full Logo Horizontal PNG
2. Replace `images/mlc-logo-signature.png` with IC email signature
3. Replace `images/business-card.png` with IC business card
4. Archive or delete `images/mlc-logo.png`
5. Generate favicon from IC Icon SVG

**Estimated Effort:** 1-2 hours  
**Risk:** Low (purely cosmetic, no functional impact)

---

### Phase 2: CSS Color Update (Medium Risk)
1. Update CSS `:root` variables (lines 20-26) to IC brand colors
2. Audit all hardcoded hex colors in inline styles
3. Update gradient definitions to use IC gold→blue→green flow
4. Test contrast ratios for accessibility

**Estimated Effort:** 3-4 hours  
**Risk:** Medium (visual consistency across site)

---

### Phase 3: Content & Copy (Medium Risk)
1. Update email/SETUP.md with IC email domain
2. Update whatsapp/WORKFLOW.md MLC references → IC
3. Review FINANCE-FLOW.md for MLC branding
4. Update meta tags, Open Graph descriptions if needed

**Estimated Effort:** 2-3 hours  
**Risk:** Low-Medium (documentation only)

---

### Phase 4: Backend Scripts (High Risk)
1. Update DB_PATH references in 4 Python scripts
2. Update dealer group detection in email-listener.py
3. Update whatsapp-webhook.py MLC references
4. Verify email credentials (info@mlcapital.co.za → IC domain)
5. Test all automation scripts after path changes

**Estimated Effort:** 4-6 hours + testing  
**Risk:** High (functional impact if paths break)

---

## ⚠️ Risks & Considerations

### 1. **Deployment Workflow**
- Site hosted on Vercel (vercel.json present)
- No build process detected (static HTML)
- Direct file replacement safe, but verify Vercel deployment triggers

### 2. **Database Paths**
- All Python scripts reference `/root/.openclaw/workspace/mlc-website/leads.db`
- This path doesn't match cloned repo location
- **Action:** Confirm correct DB path before updating scripts

### 3. **Email Credentials**
- Currently configured for `info@mlcapital.co.za`
- Requires new IMAP/SMTP credentials for IC domain
- Credentials stored in `~/.openclaw/credentials/mlcapital.json`
- **Action:** Create new IC credentials file

### 4. **Service Imagery**
- All service images (`vehicle-subscription.png`, etc.) appear generic
- No MLC/IC branding visible in thumbnails
- **Action:** Review if images need IC watermark/branding

### 5. **Empty Files**
- `images/image1.png` is 9 bytes (corrupted/empty)
- **Action:** Delete or replace

---

## 📊 Estimated Total Effort

| Phase | Hours | Risk | Priority |
|-------|-------|------|----------|
| Visual Assets | 1-2 | Low | High |
| CSS Colors | 3-4 | Medium | High |
| Content/Copy | 2-3 | Low-Med | Medium |
| Backend Scripts | 4-6 + test | High | Medium |
| **Total** | **10-15 hours** | | |

---

## ✅ Recommended Sequence

1. **Clone & backup** current repo (done)
2. **Visual asset swap** (logos, business cards, signatures)
3. **CSS color audit** - extract all hex codes, map to IC palette
4. **Documentation updates** (email, whatsapp workflows)
5. **Backend script updates** (test in staging first)
6. **Deploy to Vercel** - verify production deployment
7. **QA pass** - visual regression, functional testing

---

## 🔍 Brand Comparison: Current vs. IC Guidelines

| Element | Current Site | IC Brand Standard | Gap |
|---------|--------------|-------------------|-----|
| Primary Color | Blue `#3b82f6` | Gold `#B2752A`→`#F2C53B` | ❌ Mismatch |
| Secondary | Green `#10b981` | Blue `#0D5592`→`#6CAADD` | ❌ Mismatch |
| Logo | Generic IC text (jpg) | Official SVG/PNG logo | ⚠️ Low quality |
| Email Domain | mlcapital.co.za | interlinkedcapital.co.za | ❌ Mismatch |
| Company Name | "Interlinked Capital" ✅ | Interlinked Capital | ✅ Correct |
| Voice/Tone | Professional | Professional, approachable | ✅ Aligned |

---

**Report Generated:** March 19, 2026 06:31 UTC  
**Subagent:** Max-IC-Website-Rebrand  
**Status:** Analysis Complete

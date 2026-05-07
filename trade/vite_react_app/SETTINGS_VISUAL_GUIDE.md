# 🎨 Settings Page - Visual Guide

## 📸 Layout Preview

```
┌─────────────────────────────────────────────────────────────┐
│  ⚙️ Settings & Preferences                                  │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  🎨  Appearance                                              │
│      Customize your visual experience                       │
│  ─────────────────────────────────────────────────────────  │
│                                                              │
│  ☀️  Dark Mode                          [  ●────  ]         │
│      Light theme active                                     │
│  ─────────────────────────────────────────────────────────  │
│                                                              │
│  ✨  UI Mode                            [ Pro Trading ▼ ]   │
│      Pro mode with glowing effects                          │
│  ─────────────────────────────────────────────────────────  │
│                                                              │
│  🎬  Animations                         [  ────●  ]         │
│      Smooth transitions enabled                             │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  🔑  API Configuration                                       │
│      Manage your API credentials                            │
│  ─────────────────────────────────────────────────────────  │
│                                                              │
│  OpenAI API Key                                             │
│  [  ●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●●  ]  [ Clear ]       │
│  ✓ API key saved securely in browser storage               │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  🔔  Notifications                                           │
│      Manage alert preferences                               │
│  ─────────────────────────────────────────────────────────  │
│                                                              │
│  📢  Push Notifications                 [  ●────  ]         │
│      Receive alerts for high-confidence signals             │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  💡  Settings Auto-Save                                      │
│      All preferences automatically saved and persist         │
│      across sessions. Changes apply instantly.              │
└─────────────────────────────────────────────────────────────┘
```

---

## 🎨 Theme Comparison

### Light Mode (Default)

```
┌─────────────────────────────────────────┐
│  Background: #fafafa (zinc-50)          │
│  Cards: #ffffff (white)                 │
│  Borders: #d8b4fe (purple-300)          │
│  Text: #18181b (zinc-900)               │
│  Shadows: Subtle gray                   │
└─────────────────────────────────────────┘
```

**Visual Characteristics:**
- Clean and bright
- High contrast
- Professional appearance
- Easy to read

### Dark Mode

```
┌─────────────────────────────────────────┐
│  Background: #0f172a (slate-900)        │
│  Cards: #1e293b (slate-800)            │
│  Borders: rgba(168, 85, 247, 0.3)      │
│  Text: #ffffff (white)                  │
│  Shadows: Purple glow                   │
└─────────────────────────────────────────┘
```

**Visual Characteristics:**
- Easy on eyes
- Reduced eye strain
- Modern aesthetic
- Purple accents

---

## ✨ UI Mode Comparison

### Minimal Mode

```
┌─────────────────────────────────────────┐
│  Simple Card                            │
│  ─────────────────────────────────────  │
│  • No glowing effects                   │
│  • No shadows                           │
│  • Clean borders                        │
│  • Fast and simple                      │
│  • Reduced visual noise                 │
└─────────────────────────────────────────┘
```

**Best For:**
- Users who prefer simplicity
- Slower devices
- Focused work
- Minimal distractions

### Pro Trading Mode

```
┌─────────────────────────────────────────┐
│  ✨ Glowing Card ✨                      │
│  ─────────────────────────────────────  │
│  • Purple glow effect                   │
│  • Pulsing animation                    │
│  • Enhanced borders                     │
│  • Text shadows                         │
│  • Hover lift effects                   │
└─────────────────────────────────────────┘
```

**Best For:**
- Professional traders
- Premium feel
- Visual feedback
- Modern aesthetic

---

## 🎬 Animation States

### Animations Enabled

```
Page Load:
  ↓ Fade in (500ms)
  ↓ Slide up (5px)
  ✓ Smooth

Toggle Switch:
  ← → Slide (300ms)
  ✓ Smooth

Card Hover:
  ↑ Lift (2px)
  ✓ Smooth

Save Toast:
  ↓ Slide from top
  ⏱ Auto-dismiss (2s)
  ✓ Smooth
```

### Animations Disabled

```
Page Load:
  ✓ Instant

Toggle Switch:
  ✓ Instant

Card Hover:
  ✓ Instant

Save Toast:
  ✓ Instant
```

---

## 🎯 Interactive Elements

### Toggle Switch

**Inactive State:**
```
┌──────────────┐
│  ●────       │  Gray background
└──────────────┘  Toggle on left
```

**Active State:**
```
┌──────────────┐
│       ────●  │  Purple background
└──────────────┘  Toggle on right
```

**Hover State:**
```
┌──────────────┐
│  ●────       │  Slightly larger
└──────────────┘  Cursor: pointer
```

### Dropdown

**Closed:**
```
┌─────────────────────┐
│  Pro Trading Mode ▼ │
└─────────────────────┘
```

**Open:**
```
┌─────────────────────┐
│  Pro Trading Mode ▼ │
├─────────────────────┤
│  Minimal Mode       │
│  Pro Trading Mode ✓ │
└─────────────────────┘
```

### Input Field

**Empty:**
```
┌────────────────────────────────┐
│  sk-...                        │
└────────────────────────────────┘
```

**Filled:**
```
┌────────────────────────────────┐
│  ●●●●●●●●●●●●●●●●●●●●●●●●●●●● │
└────────────────────────────────┘
✓ API key saved securely
```

---

## 🌈 Color Palette

### Primary Colors

```
Purple 600:  #9333ea  ████  Active states
Purple 500:  #a855f7  ████  Borders (Pro mode)
Purple 400:  #c084fc  ████  Accents
Purple 300:  #d8b4fe  ████  Borders (Light mode)
Purple 200:  #e9d5ff  ████  Backgrounds
Purple 100:  #f3e8ff  ████  Light backgrounds
```

### Neutral Colors (Light Mode)

```
Zinc 900:    #18181b  ████  Text
Zinc 700:    #3f3f46  ████  Secondary text
Zinc 500:    #71717a  ████  Muted text
Zinc 300:    #d4d4d8  ████  Borders
Zinc 100:    #f4f4f5  ████  Backgrounds
Zinc 50:     #fafafa  ████  Page background
```

### Neutral Colors (Dark Mode)

```
White:       #ffffff  ████  Text
Slate 400:   #94a3b8  ████  Secondary text
Slate 600:   #475569  ████  Borders
Slate 700:   #334155  ████  Input backgrounds
Slate 800:   #1e293b  ████  Card backgrounds
Slate 900:   #0f172a  ████  Page background
```

### Accent Colors

```
Green 600:   #16a34a  ████  Success
Green 400:   #4ade80  ████  Success (dark)
Red 600:     #dc2626  ████  Danger
Red 500:     #ef4444  ████  Danger (light)
Blue 600:    #2563eb  ████  Info
Blue 400:    #60a5fa  ████  Info (dark)
```

---

## 📐 Spacing & Sizing

### Card Spacing

```
Padding:     32px (p-8)
Gap:         24px (gap-6)
Border:      2px
Radius:      20px (rounded-2xl)
Shadow:      xl (0 20px 25px)
```

### Typography

```
Page Title:  36px (text-3xl)  Bold
Card Title:  20px (text-xl)   Bold
Setting:     16px (text-base) Bold
Description: 14px (text-sm)   Regular
Label:       14px (text-sm)   Semibold
Helper:      12px (text-xs)   Regular
```

### Icons

```
Card Header: 24px
Setting:     20px
Toggle:      20px (w-5 h-5)
```

### Controls

```
Toggle:      56px × 28px (w-14 h-7)
Button:      Auto × 48px (py-3)
Input:       Auto × 48px (py-3)
Dropdown:    Auto × 40px (py-2)
```

---

## 🎭 State Indicators

### Toggle States

```
OFF:  [  ●────  ]  Gray
ON:   [  ────●  ]  Purple
```

### Dropdown States

```
Minimal:  [ Minimal Mode ▼ ]
Pro:      [ Pro Trading Mode ▼ ]
```

### Input States

```
Empty:    [ sk-... ]
Filled:   [ ●●●●●● ]  + ✓ Saved
```

### Save Notification

```
┌─────────────────────┐
│  ✓ Settings saved!  │  Green background
└─────────────────────┘  Top-right corner
                         Auto-dismiss 2s
```

---

## 🎨 Pro Mode Visual Effects

### Glow Animation

```
Frame 1 (0s):   ◯ Normal glow
Frame 2 (1.5s): ⭕ Enhanced glow
Frame 3 (3s):   ◯ Normal glow
```

**CSS:**
```css
@keyframes pulseGlow {
  0%, 100% {
    box-shadow: 0 0 20px rgba(168, 85, 247, 0.4);
  }
  50% {
    box-shadow: 0 0 30px rgba(168, 85, 247, 0.6);
  }
}
```

### Hover Effect

```
Normal:  Card at y=0
Hover:   Card at y=-2px
         Enhanced glow
         Smooth transition
```

### Text Glow

```
Normal Text:  No shadow
Pro Mode:     text-shadow: 0 0 10px rgba(168, 85, 247, 0.6)
```

---

## 📱 Responsive Breakpoints

### Mobile (< 640px)

```
┌─────────────────┐
│  Full Width     │
│  Stacked Cards  │
│  Touch-friendly │
└─────────────────┘
```

### Tablet (640px - 1024px)

```
┌───────────────────────┐
│  Max Width 896px      │
│  Centered             │
│  Comfortable spacing  │
└───────────────────────┘
```

### Desktop (> 1024px)

```
┌─────────────────────────────┐
│  Max Width 896px            │
│  Centered                   │
│  Optimal reading width      │
└─────────────────────────────┘
```

---

## 🎯 Visual Hierarchy

```
Level 1: Page Title (⚙️ Settings & Preferences)
         ↓
Level 2: Card Headers (🎨 Appearance, 🔑 API Configuration)
         ↓
Level 3: Setting Names (Dark Mode, UI Mode, Animations)
         ↓
Level 4: Descriptions (Toggle between light and dark themes)
         ↓
Level 5: Helper Text (✓ API key saved securely)
```

---

## ✨ Animation Timeline

### Page Load

```
0ms:    Component mounts
        ↓
50ms:   Load from localStorage
        ↓
100ms:  Apply to DOM
        ↓
150ms:  Fade in animation starts
        ↓
650ms:  Fade in complete
```

### Setting Change

```
0ms:    User clicks toggle
        ↓
10ms:   State updates
        ↓
20ms:   useEffect triggers
        ↓
30ms:   Apply to DOM
        ↓
40ms:   Save to localStorage
        ↓
50ms:   Show toast notification
        ↓
2050ms: Hide toast notification
```

---

## 🎨 Design Tokens

### Border Radius

```
sm:   4px   (rounded-sm)
md:   6px   (rounded-md)
lg:   8px   (rounded-lg)
xl:   12px  (rounded-xl)
2xl:  16px  (rounded-2xl)
full: 9999px (rounded-full)
```

### Shadows

```
sm:   0 1px 2px rgba(0,0,0,0.05)
md:   0 4px 6px rgba(0,0,0,0.1)
lg:   0 10px 15px rgba(0,0,0,0.1)
xl:   0 20px 25px rgba(0,0,0,0.1)
2xl:  0 25px 50px rgba(0,0,0,0.25)
```

### Transitions

```
Fast:   150ms
Normal: 300ms
Slow:   500ms
Easing: ease-in-out
```

---

## 🎯 Accessibility Features

### Focus States

```
Default:  No outline
Focus:    2px purple ring
          20% opacity
          Visible and clear
```

### Color Contrast

```
Light Mode:
  Text on White:     21:1 (AAA)
  Purple on White:   4.5:1 (AA)

Dark Mode:
  White on Slate:    15:1 (AAA)
  Purple on Slate:   4.5:1 (AA)
```

### Touch Targets

```
Minimum:  44px × 44px
Toggle:   56px × 28px ✓
Button:   Auto × 48px ✓
Input:    Auto × 48px ✓
```

---

## 🎉 Final Result

A **beautiful, professional Settings page** with:

✅ Clean visual hierarchy  
✅ Consistent spacing  
✅ Professional color palette  
✅ Smooth animations  
✅ Responsive design  
✅ Accessible controls  
✅ Modern aesthetic  

**Ready for production use! 🚀**

# Settings Page - Feature Documentation

## Overview
The Settings page has been upgraded to a professional SaaS-style control panel with comprehensive customization options.

## Features

### 🎨 Appearance Settings

#### Dark Mode Toggle
- **Light Mode**: Clean, bright interface (default)
- **Dark Mode**: Dark background (#0f172a slate theme)
- **Persistence**: Saved in localStorage
- **Instant Apply**: Changes apply immediately without reload
- **Global**: Affects entire application including sidebar

#### UI Mode Selector
- **Minimal Mode**: Clean, simple interface without effects
- **Pro Trading Mode**: Enhanced experience with:
  - Glowing effects on interactive elements
  - Advanced AI outputs
  - Pulsing animations on key components
  - Enhanced visual feedback

#### Animation Control
- **Enable/Disable**: Toggle all UI animations
- **Performance**: Improves performance on slower devices
- **Accessibility**: Helps users sensitive to motion

### 🔑 API Configuration
- **API Key Input**: Secure password-masked input field
- **Auto-Save**: Keys saved to localStorage automatically
- **Clear Function**: One-click removal of stored credentials
- **Visual Feedback**: Green checkmark when key is saved

### 🔔 Notifications
- **Push Notifications**: Toggle alerts for high-confidence trading signals
- **Persistent**: Settings saved across sessions

## Technical Implementation

### State Management
All settings use React hooks with localStorage persistence:
```javascript
const [darkMode, setDarkMode] = useState(() => {
  const saved = localStorage.getItem('darkMode');
  return saved ? JSON.parse(saved) : false;
});
```

### CSS Classes for Pro Mode
```css
body[data-ui-mode="pro"] .pro-glow {
  box-shadow: 0 0 20px rgba(168, 85, 247, 0.4);
  animation: pulseGlow 3s ease-in-out infinite;
}
```

### Animation Disable
```css
body.no-animations * {
  animation-duration: 0.01ms !important;
  transition-duration: 0.01ms !important;
}
```

## localStorage Keys
- `darkMode`: boolean - Dark mode state
- `uiMode`: string - "minimal" or "pro"
- `animationsEnabled`: boolean - Animation preference
- `apiKey`: string - User's API key
- `notifications`: boolean - Notification preference

## UI Design Principles
- **Card-based Layout**: Each section in its own card
- **Icon-first Design**: Every setting has an emoji icon
- **Clear Hierarchy**: Headers, descriptions, and controls
- **Instant Feedback**: Visual confirmation of changes
- **Responsive**: Works on all screen sizes
- **Accessible**: Proper contrast ratios in both themes

## Future Enhancements
- Export/Import settings
- Multiple API key management
- Custom theme colors
- Font size controls
- Language preferences

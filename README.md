# 🌍 PlanetPulse - Environmental Impact Tracker

A comprehensive web application for tracking your environmental footprint including carbon emissions, water usage, and air quality impact.

## ✨ Features

- **Carbon Footprint Tracking** - Monitor emissions from transport, energy, and food
- **Water Usage Monitoring** - Track daily water consumption across all activities
- **Air Quality Impact** - Calculate NOx and PM2.5 pollution from your activities
- **Historical Analytics** - View trends and patterns over time
- **Calendar View** - Monthly visualization of your environmental impact
- **Gamification** - Earn badges for consistent tracking and low-impact days
- **Dark Mode** - Easy on the eyes, day or night
- **Modern UI** - Beautiful gradient design with smooth animations

## 🎨 Modern Design

PlanetPulse features an ultra-modern, premium UI with:
- **Gradient Color Palette** - Cyan → Blue → Purple gradients throughout
- **Glassmorphism Effects** - Frosted glass-style cards and components
- **Smooth Animations** - Fade-in effects, hover transitions, and micro-interactions
- **Responsive Design** - Optimized for all screen sizes
- **Dark Mode Support** - Seamless theme switching with enhanced visuals
- **Contemporary Typography** - Inter & Outfit font families

## 🚀 Quick Start

### Prerequisites
- Python 3.7+
- pip

### Installation

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd ecotracker
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**
   ```bash
   python app.py
   ```

4. **Access the application**
   - Open your browser and navigate to: http://localhost:5000/

## 📊 Database

The application uses SQLite and automatically creates the database on first run. No manual setup required!

**Database file:** `carbon.db` (auto-generated)

**Tables:**
- `users` - User accounts
- `emission_factors` - Emission calculation factors
- `calculations` - Carbon footprint logs
- `calculation_details` - Detailed breakdowns
- `water_logs` - Water usage tracking
- `pollution_logs` - Pollution calculations

## 🎯 Usage

### 1. Register an Account
Create your free account to start tracking

### 2. Log Your Daily Impact
Enter your daily activities:
- Transportation (car, bike, bus, metro, flights)
- Home energy (electricity, LPG)
- Food consumption (veg/non-veg)
- Water usage (bathing, washing, etc.)

### 3. View Your Results
Get detailed insights including:
- Total carbon emissions
- Annual projections
- Water footprint
- Air quality impact
- Comparison with previous days

### 4. Track Your Progress
- View history of all logs
- Check calendar for monthly overview
- Earn badges for achievements

## 🏆 Badges

Earn badges by:
- **First Step** - Log your first entry
- **Consistent Tracker** - Log 7+ entries
- **Low Impact Hero** - Achieve <100kg CO₂ in a day
- **Green Streak** - 3 consecutive low-emission days

## 🔧 Tech Stack

### Backend
- **Framework:** Flask 3.0.0
- **Database:** SQLite3
- **Authentication:** Werkzeug password hashing
- **Session Management:** Flask sessions

### Frontend
- **HTML5** - Semantic markup
- **CSS3** - Modern styling with CSS variables
- **JavaScript** - Vanilla JS for interactivity
- **Icons:** Font Awesome 6.5.1
- **Fonts:** Google Fonts (Inter, Outfit)

## 📂 Project Structure

```
ecotracker/
├── app.py                      # Main Flask application
├── requirements.txt            # Python dependencies
├── carbon.db                   # SQLite database (auto-generated)
├── README.md                   # Project documentation
├── static/
│   ├── css/
│   │   └── modern-theme.css   # Modern UI styles
│   ├── js/
│   │   ├── main.js
│   │   ├── daily_log.js
│   │   └── calendar.js
│   └── img/
│       └── logo.png
└── templates/
    ├── base.html              # Modern base template
    ├── index.html             # Modern homepage
    ├── calculate.html         # Carbon calculator
    ├── result.html            # Calculation results
    ├── history.html           # User history
    ├── calendar.html          # Calendar view
    ├── water.html             # Water tracker
    ├── pollution.html         # Pollution info
    ├── login.html             # Login page
    ├── register.html          # Registration page
    └── admin_factors.html     # Admin panel
```

## 🌟 Key Routes

| Route | Description |
|-------|-------------|
| `/` | Homepage with modern UI |
| `/register` | User registration |
| `/login` | User login |
| `/logout` | User logout |
| `/calculate` | Carbon footprint calculator |
| `/result/<id>` | View calculation details |
| `/history` | View all logs |
| `/calendar` | Monthly calendar view |
| `/water` | Water usage tracker |
| `/pollution` | Pollution calculator & info |
| `/admin/factors` | Manage emission factors |

## 🔐 Security Features

- Password hashing with Werkzeug
- Session-based authentication
- CSRF protection (Flask built-in)
- SQL injection prevention (parameterized queries)

## 📈 Emission Factors

Default emission factors (can be customized via admin panel):

| Category | Factor | Unit |
|----------|--------|------|
| Car (Petrol) | 0.192 | kg CO₂/km |
| Bike (Petrol) | 0.075 | kg CO₂/km |
| Bus | 0.105 | kg CO₂/km |
| Metro | 0.041 | kg CO₂/km |
| Flight (Short) | 0.15 | kg CO₂/km |
| Electricity | 0.82 | kg CO₂/kWh |
| LPG Cylinder | 42.5 | kg CO₂/cylinder |
| Veg Diet | 100 | kg CO₂/month |
| Non-veg Diet | 200 | kg CO₂/month |

## 🎯 Future Enhancements

- [ ] Data visualization with charts
- [ ] Export data to CSV/PDF
- [ ] Social sharing features
- [ ] Community challenges
- [ ] Mobile app version
- [ ] API for third-party integrations
- [ ] Multi-language support
- [ ] Advanced analytics dashboard

## 📱 Responsive Design

The application is fully responsive and works seamlessly on:
- Desktop (1920px+)
- Laptop (1280px - 1920px)
- Tablet (768px - 1280px)
- Mobile (< 768px)

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

This project is open source and available under the MIT License.

## 🌱 Make a Difference

Every small action counts. Start tracking your environmental impact today and join the movement towards a sustainable future!

---

**Made with 💚 for the Planet**

# 🚨 Honeypot Intelligence System

A sophisticated honeypot system designed to detect and monitor potential drug dealer activity through multiple channels and interfaces.

## ⚠️ DISCLAIMER

**This system is for EDUCATIONAL and RESEARCH purposes ONLY. All content is fictional and designed to detect illegal activity. This honeypot is intended for use by law enforcement, researchers, and cybersecurity professionals.**

## 🎯 Purpose

This honeypot system is designed to:
- Monitor and capture potential drug dealer communications
- Analyze message patterns and keyword usage
- Provide real-time intelligence on suspicious activities
- Serve as a research tool for understanding online drug markets
- Assist law enforcement in identifying potential criminal activity

## 🏗️ System Architecture

### Core Components
- **Flask Web Application**: Main server handling all requests and data processing
- **Keyword Detection Engine**: Advanced pattern matching for drug-related terms
- **Real-time Logging**: Comprehensive logging of all interactions
- **Analytics Dashboard**: Real-time monitoring and data visualization
- **Multiple Interface Types**: Various platforms to attract different types of targets

### Interfaces
1. **Main Advertisement** (`/`) - Primary dealer advertisement
2. **Chat System** (`/chat`) - Interactive chat interface
3. **Telegram Interface** (`/telegram`) - Telegram-style messaging
4. **Instagram Profile** (`/instagram`) - Instagram-style social media profile
5. **Telegram Ad** (`/telegram_ad`) - Telegram advertisement format
6. **General Ad** (`/ad`) - Alternative advertisement format

## 🚀 Features

### Intelligence Gathering
- **IP Address Tracking**: Records all visitor IP addresses
- **User Agent Analysis**: Captures browser and device information
- **Referrer Tracking**: Monitors traffic sources
- **Timestamp Logging**: Precise timing of all interactions
- **Keyword Detection**: Identifies drug-related terminology

### Real-time Monitoring
- **Live Dashboard**: Real-time statistics and metrics
- **Keyword Frequency Analysis**: Charts showing most common terms
- **Geographic Distribution**: IP-based location analysis
- **Activity Patterns**: Time-based activity analysis
- **Flagged Message Tracking**: Immediate alerts for suspicious content

### Data Export & Analysis
- **JSON Export**: Download captured data for analysis
- **Filtering & Search**: Advanced search capabilities
- **Statistical Analysis**: Comprehensive metrics and insights
- **Correlation Analysis**: Pattern recognition across messages

## 🛠️ Installation & Setup

### Prerequisites
- Python 3.7 or higher
- pip package manager

### Installation Steps

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd honeypot
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Run the application**
   ```bash
   python app.py
   ```

4. **Access the system**
   - Main System: http://localhost:5000
   - Dashboard: http://localhost:5000/dashboard
   - Logs: http://localhost:5000/logs
   - Analytics: http://localhost:5000/analytics

## 📊 Usage Guide

### Starting the Honeypot

1. **Launch the system**
   ```bash
   python app.py
   ```

2. **Monitor startup messages**
   - System will display all available endpoints
   - Check for any error messages
   - Verify log file creation

3. **Access the dashboard**
   - Navigate to `/dashboard` for real-time monitoring
   - View captured data and statistics
   - Monitor flagged messages

### Monitoring Activity

1. **Real-time Dashboard**
   - Total message count
   - Flagged message count
   - Unique IP addresses
   - Keyword frequency charts

2. **Log Analysis**
   - View all captured messages
   - Filter by flagged status
   - Search by content or IP
   - Export data for external analysis

3. **Analytics**
   - Time-based activity patterns
   - Geographic distribution
   - Keyword correlation analysis
   - Trend identification

### Data Management

1. **Log Files**
   - `honeypot.log`: System activity logs
   - In-memory storage for real-time access
   - Automatic cleanup to prevent memory issues

2. **Data Export**
   - JSON format export
   - Filtered data export
   - Complete dataset download

## 🔍 Keyword Detection

### Drug-Related Terms
The system monitors for various categories of keywords:

- **Substances**: weed, cocaine, heroin, meth, ecstasy, LSD, marijuana
- **Pharmaceuticals**: xanax, valium, adderall, oxy, percocet
- **Actions**: buy, sell, dealer, plug, connect, hookup, score
- **Effects**: get high, trip, roll, nod, buzz, lit, faded

### Detection Features
- **Case-insensitive matching**
- **Multiple keyword detection per message**
- **Real-time flagging**
- **Statistical tracking**

## 🛡️ Security Considerations

### Legal Compliance
- **Educational Purpose**: System designed for research only
- **Law Enforcement**: Intended for authorized use
- **Data Protection**: Secure handling of captured information
- **Privacy**: Respect for legal boundaries

### Technical Security
- **Input Validation**: Sanitized user inputs
- **Error Handling**: Comprehensive error management
- **Logging Security**: Secure log file handling
- **Access Control**: Monitor all system access

## 📈 Analytics & Reporting

### Real-time Metrics
- Message volume tracking
- Keyword frequency analysis
- IP address distribution
- Temporal activity patterns

### Advanced Analytics
- **Correlation Analysis**: Identify related keywords
- **Geographic Mapping**: IP-based location tracking
- **Time Series Analysis**: Activity pattern recognition
- **Risk Assessment**: Automated threat scoring

### Export Capabilities
- **JSON Data Export**: Complete dataset download
- **Filtered Exports**: Custom data subsets
- **Statistical Reports**: Summary statistics
- **Timeline Analysis**: Chronological data export

## 🔧 Configuration

### Environment Variables
- **Port Configuration**: Default port 5000
- **Host Binding**: Configurable host address
- **Debug Mode**: Development vs production settings
- **Log Levels**: Adjustable logging verbosity

### Customization Options
- **Keyword Lists**: Modify detection patterns
- **Interface Styling**: Customize appearance
- **Logging Format**: Adjust log output format
- **Data Retention**: Configure storage limits

## 🚨 Monitoring & Alerts

### Real-time Alerts
- **Flagged Message Detection**: Immediate notification
- **High Activity Alerts**: Volume-based warnings
- **Suspicious Pattern Detection**: Automated threat identification
- **System Health Monitoring**: Performance alerts

### Alert Channels
- **Console Output**: Real-time terminal updates
- **Log Files**: Persistent alert storage
- **Dashboard Notifications**: Visual alert display
- **Export Alerts**: Data-driven notifications

## 📚 API Endpoints

### Data Endpoints
- `GET /chat_log` - Real-time chat data
- `GET /logs` - Complete log view
- `GET /dashboard` - Monitoring dashboard
- `GET /analytics` - Advanced analytics

### Interface Endpoints
- `GET /` - Main advertisement
- `GET /chat` - Chat interface
- `GET /telegram` - Telegram interface
- `GET /instagram` - Instagram interface
- `GET /telegram_ad` - Telegram advertisement
- `GET /ad` - General advertisement

## 🐛 Troubleshooting

### Common Issues

1. **Port Already in Use**
   ```bash
   # Change port in app.py
   app.run(debug=True, host='0.0.0.0', port=5001)
   ```

2. **Log File Permissions**
   ```bash
   # Ensure write permissions
   chmod 644 honeypot.log
   ```

3. **Template Errors**
   - Verify all template files exist
   - Check template syntax
   - Ensure proper file permissions

### Debug Mode
- Enable debug mode for detailed error messages
- Check console output for error details
- Monitor log files for system issues

## 📋 System Requirements

### Minimum Requirements
- **Python**: 3.7+
- **Memory**: 512MB RAM
- **Storage**: 100MB free space
- **Network**: Internet connectivity

### Recommended Requirements
- **Python**: 3.9+
- **Memory**: 2GB RAM
- **Storage**: 1GB free space
- **Network**: High-speed internet
- **OS**: Linux/Windows/macOS

## 🔄 Updates & Maintenance

### Regular Maintenance
- **Log Rotation**: Prevent log file bloat
- **Data Cleanup**: Remove old data
- **Security Updates**: Keep dependencies current
- **Performance Monitoring**: Track system health

### Version Updates
- **Backup Data**: Export before updates
- **Test Environment**: Verify changes
- **Rollback Plan**: Prepare for issues
- **Documentation**: Update user guides

## 📞 Support & Contact

### Documentation
- **README**: This file
- **Code Comments**: Inline documentation
- **API Documentation**: Endpoint descriptions
- **Troubleshooting**: Common issues guide

### Getting Help
- **Issue Reporting**: GitHub issues
- **Feature Requests**: Enhancement proposals
- **Bug Reports**: Problem documentation
- **Contributions**: Code improvements

## 📄 License

This project is licensed under appropriate terms for educational and research use. Please ensure compliance with local laws and regulations.

## ⚖️ Legal Notice

**IMPORTANT**: This honeypot system is designed for educational, research, and law enforcement purposes only. Users are responsible for ensuring compliance with all applicable laws and regulations. The system creators assume no liability for misuse or illegal activities.

---

**🚨 Honeypot Intelligence System - For Educational Purposes Only 🚨**

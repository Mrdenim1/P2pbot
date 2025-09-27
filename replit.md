# Overview

This application is a cryptocurrency arbitrage monitoring system that tracks price differences across multiple P2P (peer-to-peer) and spot markets. The system monitors Binance P2P, OKX P2P, and Binance Spot markets to identify profitable arbitrage opportunities, particularly for USDT trading pairs with various fiat currencies (PEN, USD, EUR, etc.). Built with Streamlit for the web interface, the application provides real-time scanning, historical data tracking, and Telegram notifications for trading alerts.

# User Preferences

Preferred communication style: Simple, everyday language.

# System Architecture

## Frontend Architecture
- **Streamlit Web Application**: Single-page application serving as the main interface for monitoring arbitrage opportunities
- **Real-time Dashboard**: Interactive charts and tables displaying current spreads, price differences, and market trends
- **Session State Management**: Maintains scanner instances and application state across user interactions

## Backend Architecture
- **Modular Scanner Design**: Separate scanner classes for each exchange (Binance P2P, OKX P2P, Binance Spot)
- **Data Processing Pipeline**: Market data flows through scanners → analyzers → data manager → UI components
- **Asynchronous Operations**: Background scanning with configurable intervals to avoid overwhelming exchange APIs
- **Rate Limiting**: Built-in delays and request throttling to comply with exchange API limitations

## Data Storage Solutions
- **JSON File Storage**: Local file-based persistence for spread history, followed offers, and spot analysis
- **In-Memory Caching**: Session state maintains live data for real-time updates
- **Historical Data Management**: Automatic cleanup of old data entries to prevent file bloat

## Market Analysis Engine
- **Cross-Market Comparison**: Calculates spreads between different P2P platforms
- **Spot Premium Analysis**: Compares P2P prices against spot market rates to identify premiums/discounts
- **Arbitrage Detection**: Identifies profitable opportunities based on configurable thresholds
- **Statistical Tracking**: Maintains performance metrics and success rates for different trading pairs

## API Integration Strategy
- **RESTful API Consumption**: Direct HTTP requests to exchange APIs using requests library
- **Fallback Mechanisms**: Mock data implementation for exchanges with restricted API access (OKX)
- **Error Handling**: Robust exception handling with graceful degradation when APIs are unavailable
- **Request Authentication**: Headers and user-agent spoofing to mimic browser requests where needed

# External Dependencies

## Exchange APIs
- **Binance P2P API**: Primary data source for Binance peer-to-peer market prices and order book data
- **Binance Spot API**: Official REST API for spot market pricing and trading pair information
- **OKX P2P API**: Limited access (requires merchant status) - currently using mock data implementation

## Data Visualization
- **Plotly**: Interactive charting library for real-time price charts, spread analysis, and market trends
- **Pandas**: Data manipulation and analysis for processing historical market data

## Notification Services
- **Telegram Bot API**: Push notifications for arbitrage alerts and trading opportunities
- **Custom notification system**: Configurable alert thresholds and rate limiting

## Core Libraries
- **Streamlit**: Web application framework providing the user interface and real-time updates
- **Requests**: HTTP client for API communications with cryptocurrency exchanges
- **JSON**: Data serialization for local storage and API communication

## Development Tools
- **Python Standard Library**: datetime, time, os for core functionality
- **Logging**: Error tracking and debugging capabilities
- **Type Hints**: Enhanced code documentation and IDE support
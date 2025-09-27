import requests
import json
from datetime import datetime
from typing import Dict, Optional
import os

class BinanceSpotScanner:
    """Binance Spot market price scanner for arbitrage analysis"""

    def __init__(self):
        self.base_url = "https://api.binance.com/api/v3"
        self.headers = {
            'Accept': 'application/json',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                          'AppleWebKit/537.36 (KHTML, like Gecko) '
                          'Chrome/91.0.4472.124 Safari/537.36'
        }
        
        # Common fiat to stablecoin mappings for price conversion
        self.fiat_symbols = {
            'USD': 'USDT',
            'EUR': 'EURUSDT',
            'BRL': 'BRLUSDT',
            'ARS': None,  # Not directly supported
            'PEN': None,  # Not directly supported  
            'COP': None,  # Not directly supported
            'MXN': None,  # Not directly supported
            'VES': None,  # Not directly supported
            'CLP': None,  # Not directly supported
            'UYU': None   # Not directly supported
        }

    def get_spot_price(self, asset: str = 'USDT', fiat: str = 'USD') -> Optional[float]:
        """Get spot price for asset/fiat pair"""
        try:
            # For USDT pairs, we need to get the price differently
            if asset == 'USDT':
                return self._get_usdt_price(fiat)
            else:
                # For other assets, get price in USDT first, then convert to fiat
                return self._get_asset_price(asset, fiat)
                
        except Exception as e:
            print(f"Error getting spot price for {asset}/{fiat}: {str(e)}")
            return None

    def _get_usdt_price(self, fiat: str) -> Optional[float]:
        """Get USDT price in specified fiat currency"""
        try:
            if fiat == 'USD':
                # USDT is pegged to USD, so price is approximately 1
                return 1.0
            
            # For other fiats, try to get exchange rate via USD conversion
            if fiat in ['EUR', 'BRL']:
                # Get fiat/USDT pair if available
                symbol = f"{fiat}USDT" if fiat != 'EUR' else "EURUSDT"
                price_data = self._get_ticker_price(symbol)
                if price_data:
                    # This gives us fiat per USDT, we need USDT per fiat
                    return 1.0 / float(price_data['price'])
            
            # For unsupported fiats, try to estimate via external API or return None
            if fiat in ['PEN', 'ARS', 'COP', 'MXN', 'VES', 'CLP', 'UYU']:
                # Try to get approximate rate via external service
                return self._get_approximate_rate('USD', fiat)
            
            return None
            
        except Exception as e:
            print(f"Error getting USDT price in {fiat}: {str(e)}")
            return None

    def _get_asset_price(self, asset: str, fiat: str) -> Optional[float]:
        """Get asset price in specified fiat currency"""
        try:
            # First get asset price in USDT
            usdt_symbol = f"{asset}USDT"
            usdt_price_data = self._get_ticker_price(usdt_symbol)
            
            if not usdt_price_data:
                return None
                
            asset_usdt_price = float(usdt_price_data['price'])
            
            # Then convert USDT to fiat
            usdt_fiat_price = self._get_usdt_price(fiat)
            
            if usdt_fiat_price is None:
                return None
                
            # Calculate final price
            return asset_usdt_price * usdt_fiat_price
            
        except Exception as e:
            print(f"Error getting {asset} price in {fiat}: {str(e)}")
            return None

    def _get_ticker_price(self, symbol: str) -> Optional[Dict]:
        """Get ticker price from Binance API"""
        try:
            url = f"{self.base_url}/ticker/price"
            params = {'symbol': symbol}
            
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            return data
            
        except requests.exceptions.RequestException as e:
            print(f"Request error for {symbol}: {str(e)}")
            return None
        except json.JSONDecodeError as e:
            print(f"JSON decode error for {symbol}: {str(e)}")
            return None
        except Exception as e:
            print(f"Unexpected error for {symbol}: {str(e)}")
            return None

    def _get_approximate_rate(self, from_currency: str, to_currency: str) -> Optional[float]:
        """Get approximate exchange rate using external API"""
        try:
            # Use a free exchange rate API for approximate rates
            # Note: In production, you might want to use a more reliable paid service
            url = f"https://api.exchangerate-api.com/v4/latest/{from_currency}"
            
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            rates = data.get('rates', {})
            
            if to_currency in rates:
                return float(rates[to_currency])
            
            return None
            
        except Exception as e:
            print(f"Error getting exchange rate {from_currency}/{to_currency}: {str(e)}")
            # Return hardcoded approximate rates as fallback
            approximate_rates: Dict[tuple[str, str], float] = {
                ('USD', 'PEN'): 3.75,   # Approximate USD to PEN
                ('USD', 'ARS'): 350.0,  # Approximate USD to ARS
                ('USD', 'COP'): 4000.0, # Approximate USD to COP
                ('USD', 'MXN'): 17.0,   # Approximate USD to MXN
                ('USD', 'VES'): 35.0,   # Approximate USD to VES
                ('USD', 'CLP'): 800.0,  # Approximate USD to CLP
                ('USD', 'UYU'): 40.0    # Approximate USD to UYU
            }
            
            return approximate_rates.get((from_currency, to_currency))

    def get_24h_ticker(self, asset: str = 'BTC', fiat: str = 'USDT') -> Optional[Dict]:
        """Get 24h ticker statistics"""
        try:
            if asset == 'USDT' and fiat == 'USD':
                # Special case for USDT/USD
                return {
                    'symbol': 'USDTUSD',
                    'price': '1.0000',
                    'priceChangePercent': '0.0000',
                    'volume': '0',
                    'timestamp': datetime.now().isoformat()
                }
            
            symbol = f"{asset}{fiat}" if fiat == 'USDT' else f"{asset}USDT"
            url = f"{self.base_url}/ticker/24hr"
            params = {'symbol': symbol}
            
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            data['timestamp'] = datetime.now().isoformat()
            
            return data
            
        except Exception as e:
            print(f"Error getting 24h ticker for {asset}/{fiat}: {str(e)}")
            return None

    def get_order_book(self, asset: str = 'BTC', fiat: str = 'USDT', limit: int = 5) -> Optional[Dict]:
        """Get order book data"""
        try:
            symbol = f"{asset}{fiat}" if fiat == 'USDT' else f"{asset}USDT"
            url = f"{self.base_url}/depth"
            params = {'symbol': symbol, 'limit': limit}
            
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            data['timestamp'] = datetime.now().isoformat()
            
            return data
            
        except Exception as e:
            print(f"Error getting order book for {asset}/{fiat}: {str(e)}")
            return None

    def get_supported_pairs(self) -> Dict[str, list]:
        """Get supported trading pairs from Binance"""
        try:
            url = f"{self.base_url}/exchangeInfo"
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            symbols = data.get('symbols', [])
            
            # Extract unique base and quote assets
            base_assets = set()
            quote_assets = set()
            
            for symbol_info in symbols:
                if symbol_info.get('status') == 'TRADING':
                    base_assets.add(symbol_info.get('baseAsset', ''))
                    quote_assets.add(symbol_info.get('quoteAsset', ''))
            
            return {
                'base_assets': sorted(list(base_assets)),
                'quote_assets': sorted(list(quote_assets))
            }
            
        except Exception as e:
            print(f"Error getting supported pairs: {str(e)}")
            # Return default supported pairs
            return {
                'base_assets': ['BTC', 'ETH', 'BNB', 'ADA', 'DOT', 'LINK', 'LTC'],
                'quote_assets': ['USDT', 'BTC', 'ETH', 'BNB']
            }

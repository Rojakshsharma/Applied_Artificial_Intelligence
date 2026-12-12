import yfinance as yf
import json


def get_stock_price(ticker_symbol: str) -> str:
    """Fetch the current price of a stock given its ticker symbol."""
    try:
        stock = yf.Ticker(ticker_symbol.upper())
        price = stock.fast_info["last_price"]
        currency = stock.fast_info["currency"]

        result = {
            "ticker": ticker_symbol.upper(),
            "price": price,
            "currency": currency
        }

        return json.dumps(result)

    except Exception as e:
        print(f"Error fetching stock price for {ticker_symbol}: {e}")

        error = {
            "error": str(e)
        }

        return json.dumps(error)


if __name__ == "__main__":
    print(get_stock_price("TSLA"))
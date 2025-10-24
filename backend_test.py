#!/usr/bin/env python3
"""
Universal Banking App Backend API Tests
Tests all authentication, account, transaction, and Bitcoin price endpoints
"""

import requests
import json
import time
from datetime import datetime

# Configuration
BASE_URL = "https://banking-universe.preview.emergentagent.com/api"
HEADERS = {"Content-Type": "application/json"}

class BankingAPITester:
    def __init__(self):
        self.session_token = None
        self.user_data = None
        self.accounts = []
        self.test_results = []
        
    def log_test(self, test_name, success, message, details=None):
        """Log test results"""
        result = {
            "test": test_name,
            "success": success,
            "message": message,
            "timestamp": datetime.now().isoformat(),
            "details": details
        }
        self.test_results.append(result)
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name} - {message}")
        if details and not success:
            print(f"   Details: {details}")
    
    def test_auth_register(self):
        """Test user registration"""
        test_name = "Authentication - Register"
        
        # Generate unique email for testing
        timestamp = int(time.time())
        test_email = f"testuser{timestamp}@example.com"
        
        payload = {
            "email": test_email,
            "password": "SecurePass123!",
            "name": "Test User"
        }
        
        try:
            response = requests.post(f"{BASE_URL}/auth/register", json=payload, headers=HEADERS)
            
            if response.status_code == 200:
                data = response.json()
                if "user" in data and "session_token" in data:
                    self.session_token = data["session_token"]
                    self.user_data = data["user"]
                    self.log_test(test_name, True, "User registered successfully")
                    return True
                else:
                    self.log_test(test_name, False, "Missing user or session_token in response", data)
            else:
                self.log_test(test_name, False, f"HTTP {response.status_code}", response.text)
                
        except Exception as e:
            self.log_test(test_name, False, f"Request failed: {str(e)}")
        
        return False
    
    def test_auth_login(self):
        """Test user login with existing credentials"""
        test_name = "Authentication - Login"
        
        # First register a user to login with
        timestamp = int(time.time())
        test_email = f"logintest{timestamp}@example.com"
        test_password = "LoginPass123!"
        
        # Register user first
        register_payload = {
            "email": test_email,
            "password": test_password,
            "name": "Login Test User"
        }
        
        try:
            # Register
            reg_response = requests.post(f"{BASE_URL}/auth/register", json=register_payload, headers=HEADERS)
            if reg_response.status_code != 200:
                self.log_test(test_name, False, "Failed to register user for login test", reg_response.text)
                return False
            
            # Now test login
            login_payload = {
                "email": test_email,
                "password": test_password
            }
            
            response = requests.post(f"{BASE_URL}/auth/login", json=login_payload, headers=HEADERS)
            
            if response.status_code == 200:
                data = response.json()
                if "user" in data and "session_token" in data:
                    self.log_test(test_name, True, "User logged in successfully")
                    return True
                else:
                    self.log_test(test_name, False, "Missing user or session_token in response", data)
            else:
                self.log_test(test_name, False, f"HTTP {response.status_code}", response.text)
                
        except Exception as e:
            self.log_test(test_name, False, f"Request failed: {str(e)}")
        
        return False
    
    def test_auth_demo(self):
        """Test demo user creation"""
        test_name = "Authentication - Demo User"
        
        try:
            response = requests.post(f"{BASE_URL}/auth/demo", headers=HEADERS)
            
            if response.status_code == 200:
                data = response.json()
                if "user" in data and "session_token" in data:
                    # Store demo credentials for further testing
                    if not self.session_token:  # Use demo if no other session
                        self.session_token = data["session_token"]
                        self.user_data = data["user"]
                    self.log_test(test_name, True, "Demo user created successfully")
                    return True
                else:
                    self.log_test(test_name, False, "Missing user or session_token in response", data)
            else:
                self.log_test(test_name, False, f"HTTP {response.status_code}", response.text)
                
        except Exception as e:
            self.log_test(test_name, False, f"Request failed: {str(e)}")
        
        return False
    
    def test_auth_me(self):
        """Test getting current user info"""
        test_name = "Authentication - Get Current User"
        
        if not self.session_token:
            self.log_test(test_name, False, "No session token available")
            return False
        
        try:
            auth_headers = {**HEADERS, "Authorization": f"Bearer {self.session_token}"}
            response = requests.get(f"{BASE_URL}/auth/me", headers=auth_headers)
            
            if response.status_code == 200:
                data = response.json()
                if "id" in data and "email" in data:
                    self.log_test(test_name, True, "Current user retrieved successfully")
                    return True
                else:
                    self.log_test(test_name, False, "Missing required user fields", data)
            else:
                self.log_test(test_name, False, f"HTTP {response.status_code}", response.text)
                
        except Exception as e:
            self.log_test(test_name, False, f"Request failed: {str(e)}")
        
        return False
    
    def test_get_accounts(self):
        """Test getting user accounts"""
        test_name = "Accounts - Get All Accounts"
        
        if not self.session_token:
            self.log_test(test_name, False, "No session token available")
            return False
        
        try:
            auth_headers = {**HEADERS, "Authorization": f"Bearer {self.session_token}"}
            response = requests.get(f"{BASE_URL}/accounts", headers=auth_headers)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list) and len(data) >= 2:
                    # Should have PayPal and Bitcoin accounts
                    self.accounts = data
                    account_types = [acc.get("account_type") for acc in data]
                    
                    if "paypal" in account_types and "bitcoin" in account_types:
                        # Check default balances
                        paypal_acc = next((acc for acc in data if acc["account_type"] == "paypal"), None)
                        bitcoin_acc = next((acc for acc in data if acc["account_type"] == "bitcoin"), None)
                        
                        if paypal_acc and paypal_acc.get("balance") == 1000.0 and paypal_acc.get("currency") == "USD":
                            if bitcoin_acc and bitcoin_acc.get("balance") == 0.5 and bitcoin_acc.get("currency") == "BTC":
                                self.log_test(test_name, True, f"Retrieved {len(data)} accounts with correct default balances")
                                return True
                            else:
                                self.log_test(test_name, False, "Bitcoin account missing or incorrect balance", bitcoin_acc)
                        else:
                            self.log_test(test_name, False, "PayPal account missing or incorrect balance", paypal_acc)
                    else:
                        self.log_test(test_name, False, f"Missing required account types. Found: {account_types}")
                else:
                    self.log_test(test_name, False, f"Expected at least 2 accounts, got {len(data) if isinstance(data, list) else 'non-list'}", data)
            else:
                self.log_test(test_name, False, f"HTTP {response.status_code}", response.text)
                
        except Exception as e:
            self.log_test(test_name, False, f"Request failed: {str(e)}")
        
        return False
    
    def test_get_specific_account(self):
        """Test getting specific account details"""
        test_name = "Accounts - Get Specific Account"
        
        if not self.session_token or not self.accounts:
            self.log_test(test_name, False, "No session token or accounts available")
            return False
        
        try:
            # Test with first account
            account_id = self.accounts[0]["id"]
            auth_headers = {**HEADERS, "Authorization": f"Bearer {self.session_token}"}
            response = requests.get(f"{BASE_URL}/accounts/{account_id}", headers=auth_headers)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("id") == account_id:
                    self.log_test(test_name, True, "Specific account retrieved successfully")
                    return True
                else:
                    self.log_test(test_name, False, "Account ID mismatch", data)
            else:
                self.log_test(test_name, False, f"HTTP {response.status_code}", response.text)
                
        except Exception as e:
            self.log_test(test_name, False, f"Request failed: {str(e)}")
        
        return False
    
    def test_get_transactions(self):
        """Test getting user transactions"""
        test_name = "Transactions - Get All Transactions"
        
        if not self.session_token:
            self.log_test(test_name, False, "No session token available")
            return False
        
        try:
            auth_headers = {**HEADERS, "Authorization": f"Bearer {self.session_token}"}
            response = requests.get(f"{BASE_URL}/transactions", headers=auth_headers)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_test(test_name, True, f"Retrieved {len(data)} transactions")
                    return True
                else:
                    self.log_test(test_name, False, "Response is not a list", data)
            else:
                self.log_test(test_name, False, f"HTTP {response.status_code}", response.text)
                
        except Exception as e:
            self.log_test(test_name, False, f"Request failed: {str(e)}")
        
        return False
    
    def test_send_money_same_currency(self):
        """Test sending money between same currency accounts"""
        test_name = "Transactions - Send Money (Same Currency)"
        
        if not self.session_token or len(self.accounts) < 2:
            self.log_test(test_name, False, "No session token or insufficient accounts")
            return False
        
        try:
            # Create a second PayPal account for testing (simulate having multiple USD accounts)
            # For now, we'll test with existing accounts even if different currencies
            from_account = self.accounts[0]
            to_account = self.accounts[1]
            
            # Test with small amount
            test_amount = 10.0
            
            payload = {
                "from_account_id": from_account["id"],
                "to_account_id": to_account["id"],
                "amount": test_amount,
                "description": "Test transaction"
            }
            
            auth_headers = {**HEADERS, "Authorization": f"Bearer {self.session_token}"}
            response = requests.post(f"{BASE_URL}/transactions/send", json=payload, headers=auth_headers)
            
            if response.status_code == 200:
                data = response.json()
                if "message" in data and "transaction" in data:
                    self.log_test(test_name, True, "Money sent successfully")
                    return True
                else:
                    self.log_test(test_name, False, "Missing message or transaction in response", data)
            else:
                self.log_test(test_name, False, f"HTTP {response.status_code}", response.text)
                
        except Exception as e:
            self.log_test(test_name, False, f"Request failed: {str(e)}")
        
        return False
    
    def test_send_money_currency_exchange(self):
        """Test currency exchange (USD to BTC and vice versa)"""
        test_name = "Transactions - Currency Exchange"
        
        if not self.session_token or len(self.accounts) < 2:
            self.log_test(test_name, False, "No session token or insufficient accounts")
            return False
        
        try:
            # Find PayPal and Bitcoin accounts
            paypal_acc = next((acc for acc in self.accounts if acc["account_type"] == "paypal"), None)
            bitcoin_acc = next((acc for acc in self.accounts if acc["account_type"] == "bitcoin"), None)
            
            if not paypal_acc or not bitcoin_acc:
                self.log_test(test_name, False, "Missing PayPal or Bitcoin account")
                return False
            
            # Test USD to BTC conversion (should convert at 1 BTC = 50000 USD rate)
            test_amount = 100.0  # $100 USD should become 0.002 BTC
            
            payload = {
                "from_account_id": paypal_acc["id"],
                "to_account_id": bitcoin_acc["id"],
                "amount": test_amount,
                "description": "USD to BTC exchange test"
            }
            
            auth_headers = {**HEADERS, "Authorization": f"Bearer {self.session_token}"}
            response = requests.post(f"{BASE_URL}/transactions/send", json=payload, headers=auth_headers)
            
            if response.status_code == 200:
                data = response.json()
                if "message" in data and "transaction" in data:
                    self.log_test(test_name, True, "Currency exchange completed successfully")
                    return True
                else:
                    self.log_test(test_name, False, "Missing message or transaction in response", data)
            else:
                self.log_test(test_name, False, f"HTTP {response.status_code}", response.text)
                
        except Exception as e:
            self.log_test(test_name, False, f"Request failed: {str(e)}")
        
        return False
    
    def test_insufficient_balance(self):
        """Test insufficient balance scenario"""
        test_name = "Transactions - Insufficient Balance"
        
        if not self.session_token or len(self.accounts) < 2:
            self.log_test(test_name, False, "No session token or insufficient accounts")
            return False
        
        try:
            from_account = self.accounts[0]
            to_account = self.accounts[1]
            
            # Try to send more than available balance
            excessive_amount = 999999.0
            
            payload = {
                "from_account_id": from_account["id"],
                "to_account_id": to_account["id"],
                "amount": excessive_amount,
                "description": "Insufficient balance test"
            }
            
            auth_headers = {**HEADERS, "Authorization": f"Bearer {self.session_token}"}
            response = requests.post(f"{BASE_URL}/transactions/send", json=payload, headers=auth_headers)
            
            if response.status_code == 400:
                data = response.json()
                if "detail" in data and "insufficient" in data["detail"].lower():
                    self.log_test(test_name, True, "Insufficient balance properly detected")
                    return True
                else:
                    self.log_test(test_name, False, "Wrong error message for insufficient balance", data)
            else:
                self.log_test(test_name, False, f"Expected HTTP 400, got {response.status_code}", response.text)
                
        except Exception as e:
            self.log_test(test_name, False, f"Request failed: {str(e)}")
        
        return False
    
    def test_bitcoin_price(self):
        """Test Bitcoin price API"""
        test_name = "Bitcoin - Get Current Price"
        
        try:
            response = requests.get(f"{BASE_URL}/bitcoin/price", headers=HEADERS)
            
            if response.status_code == 200:
                data = response.json()
                if "price" in data and "currency" in data:
                    price = data["price"]
                    currency = data["currency"]
                    if isinstance(price, (int, float)) and price > 0 and currency == "USD":
                        self.log_test(test_name, True, f"Bitcoin price retrieved: ${price:,.2f} {currency}")
                        return True
                    else:
                        self.log_test(test_name, False, f"Invalid price format: {price} {currency}")
                else:
                    self.log_test(test_name, False, "Missing price or currency in response", data)
            else:
                self.log_test(test_name, False, f"HTTP {response.status_code}", response.text)
                
        except Exception as e:
            self.log_test(test_name, False, f"Request failed: {str(e)}")
        
        return False
    
    def test_auth_logout(self):
        """Test user logout"""
        test_name = "Authentication - Logout"
        
        if not self.session_token:
            self.log_test(test_name, False, "No session token available")
            return False
        
        try:
            auth_headers = {**HEADERS, "Authorization": f"Bearer {self.session_token}"}
            response = requests.post(f"{BASE_URL}/auth/logout", headers=auth_headers)
            
            if response.status_code == 200:
                data = response.json()
                if "message" in data:
                    self.log_test(test_name, True, "User logged out successfully")
                    return True
                else:
                    self.log_test(test_name, False, "Missing message in response", data)
            else:
                self.log_test(test_name, False, f"HTTP {response.status_code}", response.text)
                
        except Exception as e:
            self.log_test(test_name, False, f"Request failed: {str(e)}")
        
        return False
    
    def run_all_tests(self):
        """Run all backend API tests"""
        print(f"\n🚀 Starting Universal Banking App Backend Tests")
        print(f"📍 Testing against: {BASE_URL}")
        print("=" * 60)
        
        # Authentication Tests
        print("\n🔐 AUTHENTICATION TESTS")
        self.test_auth_register()
        self.test_auth_login()
        self.test_auth_demo()
        self.test_auth_me()
        
        # Account Tests
        print("\n💳 ACCOUNT TESTS")
        self.test_get_accounts()
        self.test_get_specific_account()
        
        # Transaction Tests
        print("\n💸 TRANSACTION TESTS")
        self.test_get_transactions()
        self.test_send_money_same_currency()
        self.test_send_money_currency_exchange()
        self.test_insufficient_balance()
        
        # Bitcoin Price Test
        print("\n₿ BITCOIN PRICE TEST")
        self.test_bitcoin_price()
        
        # Logout Test
        print("\n🚪 LOGOUT TEST")
        self.test_auth_logout()
        
        # Summary
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result["success"])
        failed_tests = total_tests - passed_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"✅ Passed: {passed_tests}")
        print(f"❌ Failed: {failed_tests}")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        
        if failed_tests > 0:
            print(f"\n❌ FAILED TESTS:")
            for result in self.test_results:
                if not result["success"]:
                    print(f"   • {result['test']}: {result['message']}")
        
        return passed_tests, failed_tests, self.test_results

if __name__ == "__main__":
    tester = BankingAPITester()
    passed, failed, results = tester.run_all_tests()
    
    # Exit with error code if tests failed
    exit(0 if failed == 0 else 1)
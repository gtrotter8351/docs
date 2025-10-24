import React, { useEffect, useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  RefreshControl,
  TouchableOpacity,
  ActivityIndicator,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import api from '../../utils/api';
import { useAuthStore } from '../../store/authStore';

interface Account {
  id: string;
  account_type: string;
  balance: number;
  currency: string;
  account_number: string;
}

interface BitcoinPrice {
  price: number;
  currency: string;
}

export default function DashboardScreen() {
  const { user } = useAuthStore();
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [btcPrice, setBtcPrice] = useState<BitcoinPrice | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const loadData = async () => {
    try {
      const [accountsRes, priceRes] = await Promise.all([
        api.get('/accounts'),
        api.get('/bitcoin/price'),
      ]);
      setAccounts(accountsRes.data);
      setBtcPrice(priceRes.data);
    } catch (error) {
      console.error('Error loading data:', error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  const onRefresh = () => {
    setRefreshing(true);
    loadData();
  };

  const formatBalance = (balance: number, currency: string) => {
    if (currency === 'BTC') {
      return `${balance.toFixed(8)} BTC`;
    }
    return `$${balance.toFixed(2)}`;
  };

  const getAccountIcon = (type: string) => {
    return type === 'paypal' ? 'logo-paypal' : 'logo-bitcoin';
  };

  const getAccountColor = (type: string) => {
    return type === 'paypal' ? '#0070ba' : '#f7931a';
  };

  const calculateTotalUSD = () => {
    let total = 0;
    accounts.forEach((acc) => {
      if (acc.currency === 'USD') {
        total += acc.balance;
      } else if (acc.currency === 'BTC' && btcPrice) {
        total += acc.balance * btcPrice.price;
      }
    });
    return total;
  };

  if (loading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#6366f1" />
      </View>
    );
  }

  return (
    <SafeAreaView style={styles.container} edges={['top']}>
      <ScrollView
        style={styles.scrollView}
        refreshControl={
          <RefreshControl
            refreshing={refreshing}
            onRefresh={onRefresh}
            tintColor="#6366f1"
          />
        }
      >
        <View style={styles.header}>
          <View>
            <Text style={styles.greeting}>Welcome back,</Text>
            <Text style={styles.userName}>{user?.name}</Text>
          </View>
          <TouchableOpacity style={styles.notificationButton}>
            <Ionicons name="notifications-outline" size={24} color="#fff" />
          </TouchableOpacity>
        </View>

        <View style={styles.totalBalanceCard}>
          <Text style={styles.totalBalanceLabel}>Total Balance (USD)</Text>
          <Text style={styles.totalBalanceAmount}>
            ${calculateTotalUSD().toFixed(2)}
          </Text>
          {btcPrice && (
            <View style={styles.btcPriceContainer}>
              <Ionicons name="logo-bitcoin" size={16} color="#f7931a" />
              <Text style={styles.btcPrice}>
                1 BTC = ${btcPrice.price.toLocaleString()}
              </Text>
            </View>
          )}
        </View>

        <Text style={styles.sectionTitle}>Your Accounts</Text>

        {accounts.map((account) => (
          <TouchableOpacity key={account.id} style={styles.accountCard}>
            <View
              style={[
                styles.accountIcon,
                { backgroundColor: getAccountColor(account.account_type) + '20' },
              ]}
            >
              <Ionicons
                name={getAccountIcon(account.account_type)}
                size={28}
                color={getAccountColor(account.account_type)}
              />
            </View>
            <View style={styles.accountInfo}>
              <Text style={styles.accountType}>
                {account.account_type === 'paypal' ? 'PayPal' : 'Bitcoin'}
              </Text>
              <Text style={styles.accountNumber}>{account.account_number}</Text>
            </View>
            <View style={styles.accountBalance}>
              <Text style={styles.accountBalanceAmount}>
                {formatBalance(account.balance, account.currency)}
              </Text>
              {account.currency === 'BTC' && btcPrice && (
                <Text style={styles.accountBalanceUSD}>
                  ≈ ${(account.balance * btcPrice.price).toFixed(2)}
                </Text>
              )}
            </View>
          </TouchableOpacity>
        ))}

        <View style={styles.quickActions}>
          <Text style={styles.sectionTitle}>Quick Actions</Text>
          <View style={styles.quickActionsGrid}>
            <TouchableOpacity style={styles.quickActionButton}>
              <View style={styles.quickActionIcon}>
                <Ionicons name="paper-plane" size={24} color="#6366f1" />
              </View>
              <Text style={styles.quickActionText}>Send Money</Text>
            </TouchableOpacity>
            <TouchableOpacity style={styles.quickActionButton}>
              <View style={styles.quickActionIcon}>
                <Ionicons name="swap-horizontal" size={24} color="#6366f1" />
              </View>
              <Text style={styles.quickActionText}>Exchange</Text>
            </TouchableOpacity>
            <TouchableOpacity style={styles.quickActionButton}>
              <View style={styles.quickActionIcon}>
                <Ionicons name="download" size={24} color="#6366f1" />
              </View>
              <Text style={styles.quickActionText}>Receive</Text>
            </TouchableOpacity>
            <TouchableOpacity style={styles.quickActionButton}>
              <View style={styles.quickActionIcon}>
                <Ionicons name="bar-chart" size={24} color="#6366f1" />
              </View>
              <Text style={styles.quickActionText}>Analytics</Text>
            </TouchableOpacity>
          </View>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#000',
  },
  loadingContainer: {
    flex: 1,
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#000',
  },
  scrollView: {
    flex: 1,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 24,
  },
  greeting: {
    fontSize: 14,
    color: '#888',
  },
  userName: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#fff',
    marginTop: 4,
  },
  notificationButton: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: '#1a1a1a',
    justifyContent: 'center',
    alignItems: 'center',
  },
  totalBalanceCard: {
    backgroundColor: '#6366f1',
    marginHorizontal: 24,
    padding: 24,
    borderRadius: 16,
    marginBottom: 24,
  },
  totalBalanceLabel: {
    fontSize: 14,
    color: 'rgba(255, 255, 255, 0.8)',
    marginBottom: 8,
  },
  totalBalanceAmount: {
    fontSize: 36,
    fontWeight: 'bold',
    color: '#fff',
    marginBottom: 12,
  },
  btcPriceContainer: {
    flexDirection: 'row',
    alignItems: 'center',
  },
  btcPrice: {
    fontSize: 12,
    color: 'rgba(255, 255, 255, 0.8)',
    marginLeft: 6,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#fff',
    marginHorizontal: 24,
    marginBottom: 16,
  },
  accountCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#1a1a1a',
    marginHorizontal: 24,
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
  },
  accountIcon: {
    width: 48,
    height: 48,
    borderRadius: 24,
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 16,
  },
  accountInfo: {
    flex: 1,
  },
  accountType: {
    fontSize: 16,
    fontWeight: '600',
    color: '#fff',
    marginBottom: 4,
  },
  accountNumber: {
    fontSize: 12,
    color: '#888',
  },
  accountBalance: {
    alignItems: 'flex-end',
  },
  accountBalanceAmount: {
    fontSize: 16,
    fontWeight: '600',
    color: '#fff',
    marginBottom: 2,
  },
  accountBalanceUSD: {
    fontSize: 12,
    color: '#888',
  },
  quickActions: {
    marginTop: 24,
    marginBottom: 24,
  },
  quickActionsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    paddingHorizontal: 16,
  },
  quickActionButton: {
    width: '25%',
    alignItems: 'center',
    marginBottom: 16,
  },
  quickActionIcon: {
    width: 56,
    height: 56,
    borderRadius: 28,
    backgroundColor: '#1a1a1a',
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: 8,
  },
  quickActionText: {
    fontSize: 12,
    color: '#888',
    textAlign: 'center',
  },
});

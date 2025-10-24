import React, { useEffect, useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TextInput,
  TouchableOpacity,
  KeyboardAvoidingView,
  Platform,
  ActivityIndicator,
  Alert,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import api from '../../utils/api';

interface Account {
  id: string;
  account_type: string;
  balance: number;
  currency: string;
  account_number: string;
}

export default function SendScreen() {
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [fromAccount, setFromAccount] = useState<Account | null>(null);
  const [toAccount, setToAccount] = useState<Account | null>(null);
  const [amount, setAmount] = useState('');
  const [description, setDescription] = useState('');
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);

  useEffect(() => {
    loadAccounts();
  }, []);

  const loadAccounts = async () => {
    try {
      const response = await api.get('/accounts');
      setAccounts(response.data);
      if (response.data.length > 0) {
        setFromAccount(response.data[0]);
        if (response.data.length > 1) {
          setToAccount(response.data[1]);
        }
      }
    } catch (error) {
      console.error('Error loading accounts:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSend = async () => {
    if (!fromAccount || !toAccount || !amount || parseFloat(amount) <= 0) {
      Alert.alert('Error', 'Please fill in all fields with valid values');
      return;
    }

    if (parseFloat(amount) > fromAccount.balance) {
      Alert.alert('Error', 'Insufficient balance');
      return;
    }

    setSending(true);

    try {
      await api.post('/transactions/send', {
        from_account_id: fromAccount.id,
        to_account_id: toAccount.id,
        amount: parseFloat(amount),
        description: description || undefined,
      });

      Alert.alert('Success', 'Transaction completed successfully');
      setAmount('');
      setDescription('');
      await loadAccounts();
    } catch (error: any) {
      Alert.alert(
        'Error',
        error.response?.data?.detail || 'Transaction failed'
      );
    } finally {
      setSending(false);
    }
  };

  const swapAccounts = () => {
    const temp = fromAccount;
    setFromAccount(toAccount);
    setToAccount(temp);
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

  if (loading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#6366f1" />
      </View>
    );
  }

  return (
    <SafeAreaView style={styles.container} edges={['top']}>
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
        style={styles.keyboardView}
      >
        <ScrollView
          style={styles.scrollView}
          keyboardShouldPersistTaps="handled"
        >
          <View style={styles.header}>
            <Text style={styles.headerTitle}>Send Money</Text>
          </View>

          <View style={styles.content}>
            <Text style={styles.label}>From Account</Text>
            <View style={styles.accountSelector}>
              {accounts.map((account) => (
                <TouchableOpacity
                  key={account.id}
                  style={[
                    styles.accountOption,
                    fromAccount?.id === account.id &&
                      styles.accountOptionSelected,
                  ]}
                  onPress={() => setFromAccount(account)}
                >
                  <View
                    style={[
                      styles.accountIconSmall,
                      {
                        backgroundColor:
                          getAccountColor(account.account_type) + '20',
                      },
                    ]}
                  >
                    <Ionicons
                      name={getAccountIcon(account.account_type)}
                      size={20}
                      color={getAccountColor(account.account_type)}
                    />
                  </View>
                  <View style={styles.accountDetails}>
                    <Text style={styles.accountName}>
                      {account.account_type === 'paypal' ? 'PayPal' : 'Bitcoin'}
                    </Text>
                    <Text style={styles.accountBalanceText}>
                      {formatBalance(account.balance, account.currency)}
                    </Text>
                  </View>
                </TouchableOpacity>
              ))}
            </View>

            <TouchableOpacity style={styles.swapButton} onPress={swapAccounts}>
              <Ionicons name="swap-vertical" size={24} color="#6366f1" />
            </TouchableOpacity>

            <Text style={styles.label}>To Account</Text>
            <View style={styles.accountSelector}>
              {accounts.map((account) => (
                <TouchableOpacity
                  key={account.id}
                  style={[
                    styles.accountOption,
                    toAccount?.id === account.id && styles.accountOptionSelected,
                  ]}
                  onPress={() => setToAccount(account)}
                  disabled={fromAccount?.id === account.id}
                  activeOpacity={fromAccount?.id === account.id ? 1 : 0.7}
                >
                  <View
                    style={[
                      styles.accountIconSmall,
                      {
                        backgroundColor:
                          getAccountColor(account.account_type) + '20',
                        opacity: fromAccount?.id === account.id ? 0.5 : 1,
                      },
                    ]}
                  >
                    <Ionicons
                      name={getAccountIcon(account.account_type)}
                      size={20}
                      color={getAccountColor(account.account_type)}
                    />
                  </View>
                  <View style={styles.accountDetails}>
                    <Text
                      style={[
                        styles.accountName,
                        { opacity: fromAccount?.id === account.id ? 0.5 : 1 },
                      ]}
                    >
                      {account.account_type === 'paypal' ? 'PayPal' : 'Bitcoin'}
                    </Text>
                    <Text
                      style={[
                        styles.accountBalanceText,
                        { opacity: fromAccount?.id === account.id ? 0.5 : 1 },
                      ]}
                    >
                      {formatBalance(account.balance, account.currency)}
                    </Text>
                  </View>
                </TouchableOpacity>
              ))}
            </View>

            <Text style={styles.label}>Amount</Text>
            <View style={styles.inputContainer}>
              <Text style={styles.currencySymbol}>
                {fromAccount?.currency === 'BTC' ? '₿' : '$'}
              </Text>
              <TextInput
                style={styles.amountInput}
                placeholder="0.00"
                placeholderTextColor="#666"
                value={amount}
                onChangeText={setAmount}
                keyboardType="decimal-pad"
              />
              <Text style={styles.currencyLabel}>{fromAccount?.currency}</Text>
            </View>

            {fromAccount && toAccount && fromAccount.currency !== toAccount.currency && (
              <View style={styles.exchangeInfo}>
                <Ionicons name="information-circle" size={16} color="#f59e0b" />
                <Text style={styles.exchangeText}>
                  Amount will be automatically converted
                </Text>
              </View>
            )}

            <Text style={styles.label}>Description (Optional)</Text>
            <TextInput
              style={styles.descriptionInput}
              placeholder="Add a note..."
              placeholderTextColor="#666"
              value={description}
              onChangeText={setDescription}
              multiline
            />

            <TouchableOpacity
              style={[
                styles.sendButton,
                (!fromAccount || !toAccount || !amount || sending) &&
                  styles.sendButtonDisabled,
              ]}
              onPress={handleSend}
              disabled={!fromAccount || !toAccount || !amount || sending}
            >
              {sending ? (
                <ActivityIndicator color="#fff" />
              ) : (
                <>
                  <Ionicons name="paper-plane" size={20} color="#fff" />
                  <Text style={styles.sendButtonText}>Send Money</Text>
                </>
              )}
            </TouchableOpacity>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#000',
  },
  keyboardView: {
    flex: 1,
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
    paddingHorizontal: 24,
    paddingVertical: 16,
    borderBottomWidth: 1,
    borderBottomColor: '#333',
  },
  headerTitle: {
    fontSize: 28,
    fontWeight: 'bold',
    color: '#fff',
  },
  content: {
    padding: 24,
  },
  label: {
    fontSize: 14,
    fontWeight: '600',
    color: '#888',
    marginBottom: 12,
    marginTop: 8,
  },
  accountSelector: {
    flexDirection: 'row',
    gap: 12,
  },
  accountOption: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#1a1a1a',
    padding: 16,
    borderRadius: 12,
    borderWidth: 2,
    borderColor: 'transparent',
  },
  accountOptionSelected: {
    borderColor: '#6366f1',
  },
  accountIconSmall: {
    width: 40,
    height: 40,
    borderRadius: 20,
    justifyContent: 'center',
    alignItems: 'center',
    marginRight: 12,
  },
  accountDetails: {
    flex: 1,
  },
  accountName: {
    fontSize: 14,
    fontWeight: '600',
    color: '#fff',
    marginBottom: 4,
  },
  accountBalanceText: {
    fontSize: 12,
    color: '#888',
  },
  swapButton: {
    alignSelf: 'center',
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: '#1a1a1a',
    justifyContent: 'center',
    alignItems: 'center',
    marginVertical: 16,
  },
  inputContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#1a1a1a',
    borderRadius: 12,
    paddingHorizontal: 16,
    borderWidth: 1,
    borderColor: '#333',
  },
  currencySymbol: {
    fontSize: 24,
    fontWeight: '600',
    color: '#6366f1',
    marginRight: 8,
  },
  amountInput: {
    flex: 1,
    height: 56,
    fontSize: 24,
    fontWeight: '600',
    color: '#fff',
  },
  currencyLabel: {
    fontSize: 14,
    fontWeight: '600',
    color: '#888',
  },
  exchangeInfo: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#f59e0b20',
    padding: 12,
    borderRadius: 8,
    marginTop: 12,
  },
  exchangeText: {
    fontSize: 12,
    color: '#f59e0b',
    marginLeft: 8,
  },
  descriptionInput: {
    backgroundColor: '#1a1a1a',
    borderRadius: 12,
    padding: 16,
    color: '#fff',
    fontSize: 16,
    minHeight: 80,
    textAlignVertical: 'top',
    borderWidth: 1,
    borderColor: '#333',
  },
  sendButton: {
    flexDirection: 'row',
    backgroundColor: '#6366f1',
    borderRadius: 12,
    height: 56,
    justifyContent: 'center',
    alignItems: 'center',
    marginTop: 24,
  },
  sendButtonDisabled: {
    backgroundColor: '#333',
  },
  sendButtonText: {
    color: '#fff',
    fontSize: 16,
    fontWeight: '600',
    marginLeft: 8,
  },
});

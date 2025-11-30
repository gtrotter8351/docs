import React, { useEffect, useState, useRef } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  Alert,
  Animated,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import api from '../../utils/api';

interface GameState {
  coins: number;
  total_clicks: number;
  total_coins_earned: number;
  click_value: number;
  coins_per_second: number;
  upgrades: Record<string, number>;
  achievements: string[];
  daily_streak: number;
  last_daily_claim: string | null;
  offline_earnings: number;
  new_achievements: string[];
  upgrades_available: Record<string, any>;
  all_achievements: any[];
}

export default function EarnScreen() {
  const [gameState, setGameState] = useState<GameState | null>(null);
  const [loading, setLoading] = useState(true);
  const [clicking, setClicking] = useState(false);
  const [showUpgrades, setShowUpgrades] = useState(false);
  const [showAchievements, setShowAchievements] = useState(false);
  
  const coinAnim = useRef(new Animated.Value(1)).current;
  const floatingCoins = useRef<any[]>([]);

  useEffect(() => {
    loadGameState();
    
    // Auto-save and update CPS every second
    const interval = setInterval(() => {
      if (gameState && gameState.coins_per_second > 0) {
        setGameState(prev => prev ? {
          ...prev,
          coins: prev.coins + prev.coins_per_second,
          total_coins_earned: prev.total_coins_earned + prev.coins_per_second,
        } : null);
      }
    }, 1000);
    
    return () => clearInterval(interval);
  }, [gameState?.coins_per_second]);

  const loadGameState = async () => {
    try {
      const response = await api.get('/game/state');
      setGameState(response.data);
      
      // Show offline earnings if any
      if (response.data.offline_earnings > 0) {
        Alert.alert(
          'Welcome Back!',
          `You earned ${response.data.offline_earnings.toFixed(2)} coins while you were away!`,
          [
            {
              text: 'Collect',
              onPress: async () => {
                await api.post('/game/claim-offline');
                await loadGameState();
              },
            },
          ]
        );
      }
      
      // Check for new achievements
      if (response.data.new_achievements.length > 0) {
        await claimAchievements();
      }
    } catch (error) {
      console.error('Error loading game state:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleClick = async () => {
    if (clicking || !gameState) return;
    
    setClicking(true);
    
    // Animate coin
    Animated.sequence([
      Animated.timing(coinAnim, {
        toValue: 0.9,
        duration: 50,
        useNativeDriver: true,
      }),
      Animated.timing(coinAnim, {
        toValue: 1,
        duration: 50,
        useNativeDriver: true,
      }),
    ]).start();
    
    try {
      const response = await api.post('/game/click');
      setGameState(prev => prev ? {
        ...prev,
        coins: prev.coins + response.data.coins_earned,
        total_clicks: response.data.total_clicks,
        total_coins_earned: prev.total_coins_earned + response.data.coins_earned,
      } : null);
    } catch (error) {
      console.error('Error registering click:', error);
    } finally {
      setClicking(false);
    }
  };

  const purchaseUpgrade = async (upgradeId: string) => {
    try {
      const response = await api.post('/game/upgrade', { upgrade_id: upgradeId });
      Alert.alert('Success', `Upgrade purchased! New level: ${response.data.new_level}`);
      await loadGameState();
    } catch (error: any) {
      Alert.alert('Error', error.response?.data?.detail || 'Failed to purchase upgrade');
    }
  };

  const claimDaily = async () => {
    try {
      const response = await api.post('/game/claim-daily');
      Alert.alert(
        'Daily Bonus!',
        `You received ${response.data.bonus} coins!\nStreak: ${response.data.streak} days`
      );
      await loadGameState();
    } catch (error: any) {
      Alert.alert('Error', error.response?.data?.detail || 'Failed to claim daily bonus');
    }
  };

  const claimAchievements = async () => {
    try {
      const response = await api.post('/game/claim-achievement');
      if (response.data.achievements.length > 0) {
        Alert.alert(
          'Achievement Unlocked!',
          response.data.achievements.map((a: any) => `🏆 ${a.name}: +${a.reward} coins`).join('\n')
        );
        await loadGameState();
      }
    } catch (error) {
      console.error('Error claiming achievements:', error);
    }
  };

  const canClaimDaily = () => {
    if (!gameState?.last_daily_claim) return true;
    const lastClaim = new Date(gameState.last_daily_claim);
    const now = new Date();
    const diff = now.getTime() - lastClaim.getTime();
    return diff >= 86400000; // 24 hours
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
      <ScrollView style={styles.scrollView}>
        <View style={styles.header}>
          <Text style={styles.headerTitle}>Currency Clicker</Text>
          <TouchableOpacity style={styles.infoButton} onPress={() => setShowAchievements(!showAchievements)}>
            <Ionicons name="trophy" size={24} color="#fff" />
          </TouchableOpacity>
        </View>

        {/* Coins Display */}
        <View style={styles.coinsCard}>
          <Text style={styles.coinsLabel}>Your Coins</Text>
          <Text style={styles.coinsAmount}>{gameState?.coins.toFixed(2) || '0'}</Text>
          <View style={styles.statsRow}>
            <View style={styles.stat}>
              <Ionicons name="finger-print" size={16} color="#888" />
              <Text style={styles.statText}>{gameState?.total_clicks || 0} clicks</Text>
            </View>
            <View style={styles.stat}>
              <Ionicons name="trending-up" size={16} color="#888" />
              <Text style={styles.statText}>{gameState?.coins_per_second.toFixed(1) || 0}/s</Text>
            </View>
          </View>
        </View>

        {/* Click Button */}
        <View style={styles.clickContainer}>
          <TouchableOpacity
            activeOpacity={0.8}
            onPress={handleClick}
            disabled={clicking}
          >
            <Animated.View style={[styles.clickButton, { transform: [{ scale: coinAnim }] }]}>
              <Ionicons name="cash" size={80} color="#f59e0b" />
              <Text style={styles.clickValue}>+{gameState?.click_value.toFixed(0)}</Text>
            </Animated.View>
          </TouchableOpacity>
          <Text style={styles.clickHint}>Tap to earn coins!</Text>
        </View>

        {/* Daily Bonus */}
        <TouchableOpacity
          style={[styles.dailyButton, !canClaimDaily() && styles.dailyButtonDisabled]}
          onPress={claimDaily}
          disabled={!canClaimDaily()}
        >
          <Ionicons name="gift" size={24} color={canClaimDaily() ? '#6366f1' : '#666'} />
          <View style={styles.dailyInfo}>
            <Text style={[styles.dailyText, !canClaimDaily() && styles.dailyTextDisabled]}>
              Daily Bonus
            </Text>
            <Text style={styles.dailyStreak}>Streak: {gameState?.daily_streak || 0} days</Text>
          </View>
          {canClaimDaily() && (
            <View style={styles.claimBadge}>
              <Text style={styles.claimText}>CLAIM</Text>
            </View>
          )}
        </TouchableOpacity>

        {/* Upgrades Section */}
        <View style={styles.section}>
          <TouchableOpacity
            style={styles.sectionHeader}
            onPress={() => setShowUpgrades(!showUpgrades)}
          >
            <Text style={styles.sectionTitle}>Upgrades & Multipliers</Text>
            <Ionicons
              name={showUpgrades ? 'chevron-up' : 'chevron-down'}
              size={24}
              color="#fff"
            />
          </TouchableOpacity>

          {showUpgrades && (
            <View style={styles.upgradesList}>
              {Object.entries(gameState?.upgrades_available || {}).map(([id, upgrade]: [string, any]) => {
                const currentLevel = gameState?.upgrades[id] || 0;
                const cost = upgrade.cost * Math.pow(1.5, currentLevel);
                const maxed = currentLevel >= upgrade.level_max;
                const canAfford = (gameState?.coins || 0) >= cost;

                return (
                  <TouchableOpacity
                    key={id}
                    style={[
                      styles.upgradeCard,
                      !canAfford && styles.upgradeCardDisabled,
                      maxed && styles.upgradeCardMaxed,
                    ]}
                    onPress={() => purchaseUpgrade(id)}
                    disabled={!canAfford || maxed}
                  >
                    <View style={styles.upgradeHeader}>
                      <Text style={styles.upgradeName}>{upgrade.name}</Text>
                      <Text style={styles.upgradeLevel}>Lv. {currentLevel}/{upgrade.level_max}</Text>
                    </View>
                    <View style={styles.upgradeDetails}>
                      {upgrade.cps && (
                        <Text style={styles.upgradeEffect}>+{upgrade.cps}/s</Text>
                      )}
                      {upgrade.multiplier && (
                        <Text style={styles.upgradeEffect}>x{upgrade.multiplier} click</Text>
                      )}
                    </View>
                    <View style={styles.upgradeCost}>
                      {maxed ? (
                        <Text style={styles.maxedText}>MAX LEVEL</Text>
                      ) : (
                        <>
                          <Ionicons name="cash" size={16} color={canAfford ? '#10b981' : '#666'} />
                          <Text style={[styles.costText, !canAfford && styles.costTextDisabled]}>
                            {cost.toFixed(0)}
                          </Text>
                        </>
                      )}
                    </View>
                  </TouchableOpacity>
                );
              })}
            </View>
          )}
        </View>

        {/* Achievements Section */}
        {showAchievements && (
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Achievements</Text>
            <View style={styles.achievementsList}>
              {gameState?.all_achievements.map((achievement: any) => {
                const unlocked = gameState.achievements.includes(achievement.id);
                return (
                  <View
                    key={achievement.id}
                    style={[
                      styles.achievementCard,
                      unlocked && styles.achievementUnlocked,
                    ]}
                  >
                    <Ionicons
                      name={unlocked ? 'trophy' : 'trophy-outline'}
                      size={32}
                      color={unlocked ? '#f59e0b' : '#666'}
                    />
                    <View style={styles.achievementInfo}>
                      <Text style={[styles.achievementName, unlocked && styles.achievementNameUnlocked]}>
                        {achievement.name}
                      </Text>
                      <Text style={styles.achievementDesc}>{achievement.desc}</Text>
                      <Text style={styles.achievementReward}>Reward: {achievement.reward} coins</Text>
                    </View>
                  </View>
                );
              })}
            </View>
          </View>
        )}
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
    borderBottomWidth: 1,
    borderBottomColor: '#333',
  },
  headerTitle: {
    fontSize: 28,
    fontWeight: 'bold',
    color: '#fff',
  },
  infoButton: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: '#1a1a1a',
    justifyContent: 'center',
    alignItems: 'center',
  },
  coinsCard: {
    backgroundColor: '#10b981',
    marginHorizontal: 24,
    marginTop: 24,
    padding: 24,
    borderRadius: 16,
  },
  coinsLabel: {
    fontSize: 14,
    color: 'rgba(255, 255, 255, 0.8)',
    marginBottom: 8,
  },
  coinsAmount: {
    fontSize: 48,
    fontWeight: 'bold',
    color: '#fff',
    marginBottom: 12,
  },
  statsRow: {
    flexDirection: 'row',
    gap: 24,
  },
  stat: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  statText: {
    fontSize: 14,
    color: 'rgba(255, 255, 255, 0.8)',
  },
  clickContainer: {
    alignItems: 'center',
    paddingVertical: 32,
  },
  clickButton: {
    width: 160,
    height: 160,
    borderRadius: 80,
    backgroundColor: '#1a1a1a',
    justifyContent: 'center',
    alignItems: 'center',
    borderWidth: 4,
    borderColor: '#f59e0b',
    position: 'relative',
  },
  clickValue: {
    position: 'absolute',
    bottom: 8,
    fontSize: 16,
    fontWeight: 'bold',
    color: '#10b981',
  },
  clickHint: {
    marginTop: 16,
    fontSize: 14,
    color: '#888',
  },
  dailyButton: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#6366f120',
    marginHorizontal: 24,
    padding: 16,
    borderRadius: 12,
    borderWidth: 2,
    borderColor: '#6366f1',
    marginBottom: 24,
  },
  dailyButtonDisabled: {
    backgroundColor: '#1a1a1a',
    borderColor: '#333',
  },
  dailyInfo: {
    flex: 1,
    marginLeft: 12,
  },
  dailyText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#fff',
  },
  dailyTextDisabled: {
    color: '#666',
  },
  dailyStreak: {
    fontSize: 12,
    color: '#888',
    marginTop: 2,
  },
  claimBadge: {
    backgroundColor: '#6366f1',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 12,
  },
  claimText: {
    fontSize: 12,
    fontWeight: 'bold',
    color: '#fff',
  },
  section: {
    marginHorizontal: 24,
    marginBottom: 24,
  },
  sectionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 16,
  },
  sectionTitle: {
    fontSize: 20,
    fontWeight: '600',
    color: '#fff',
    marginBottom: 16,
  },
  upgradesList: {
    gap: 12,
  },
  upgradeCard: {
    backgroundColor: '#1a1a1a',
    padding: 16,
    borderRadius: 12,
    borderWidth: 2,
    borderColor: '#10b981',
  },
  upgradeCardDisabled: {
    borderColor: '#333',
    opacity: 0.6,
  },
  upgradeCardMaxed: {
    borderColor: '#f59e0b',
    backgroundColor: '#f59e0b20',
  },
  upgradeHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 8,
  },
  upgradeName: {
    fontSize: 16,
    fontWeight: '600',
    color: '#fff',
  },
  upgradeLevel: {
    fontSize: 14,
    color: '#888',
  },
  upgradeDetails: {
    marginBottom: 8,
  },
  upgradeEffect: {
    fontSize: 14,
    color: '#10b981',
  },
  upgradeCost: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  costText: {
    fontSize: 14,
    fontWeight: '600',
    color: '#10b981',
  },
  costTextDisabled: {
    color: '#666',
  },
  maxedText: {
    fontSize: 12,
    fontWeight: 'bold',
    color: '#f59e0b',
  },
  achievementsList: {
    gap: 12,
  },
  achievementCard: {
    flexDirection: 'row',
    backgroundColor: '#1a1a1a',
    padding: 16,
    borderRadius: 12,
    gap: 16,
  },
  achievementUnlocked: {
    backgroundColor: '#f59e0b20',
    borderWidth: 1,
    borderColor: '#f59e0b',
  },
  achievementInfo: {
    flex: 1,
  },
  achievementName: {
    fontSize: 16,
    fontWeight: '600',
    color: '#666',
    marginBottom: 4,
  },
  achievementNameUnlocked: {
    color: '#fff',
  },
  achievementDesc: {
    fontSize: 14,
    color: '#888',
    marginBottom: 4,
  },
  achievementReward: {
    fontSize: 12,
    color: '#10b981',
  },
});

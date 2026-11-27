import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// Runtime / compile-time API wiring.
///
/// Release builds default to API (`http://127.0.0.1:8787` + adb reverse on LDPlayer).
/// Debug/tests stay fixtures-first unless toggled or `--dart-define=USE_API=true`.
///
/// Preferences (我的):
/// - 使用接口数据 — persisted
/// - 接口地址 — persisted (overrides dart-define `API_BASE`)
abstract final class AppConfig {
  static const _kUseApi = 'use_api';
  static const _kApiBase = 'api_base_url';
  static const _kAutoRefreshSeconds = 'auto_refresh_seconds';
  // Legacy minutes key — migrated once into seconds.
  static const _kAutoRefreshMinutes = 'auto_refresh_minutes';

  /// Default auto-refresh when API is on (0 = off). Near-real-time (~1s).
  static const defaultAutoRefreshSeconds = 1;

  /// Compile-time default. Phone on LAN: set your PC IP, e.g. http://192.168.1.10:8787
  static const defaultApiBaseUrl = String.fromEnvironment(
    'API_BASE',
    defaultValue: 'http://127.0.0.1:8787',
  );

  /// Opt-in via dart-define (useful for debug).
  static const useApiDefine = bool.fromEnvironment('USE_API', defaultValue: false);

  /// Runtime override from 我的 settings. Null = use define / release default.
  static bool? runtimeUseApi;

  /// Runtime base URL override. Null = [defaultApiBaseUrl].
  static String? runtimeApiBaseUrl;

  /// Seconds between silent reloads. Null = [defaultAutoRefreshSeconds].
  static int? runtimeAutoRefreshSeconds;

  static String get apiBaseUrl {
    final custom = runtimeApiBaseUrl?.trim();
    if (custom != null && custom.isNotEmpty) return custom;
    return defaultApiBaseUrl;
  }

  static bool get useApi => runtimeUseApi ?? (useApiDefine || kReleaseMode);

  static bool get hasApiBase => useApi && apiBaseUrl.trim().isNotEmpty;

  static int get autoRefreshSeconds =>
      runtimeAutoRefreshSeconds ?? defaultAutoRefreshSeconds;

  /// Auto-refresh only when API mode is on and interval > 0.
  static bool get autoRefreshEnabled => useApi && autoRefreshSeconds > 0;

  /// Load persisted overrides. Call once before [LotteryRepository.init].
  static Future<void> load() async {
    final prefs = await SharedPreferences.getInstance();
    if (prefs.containsKey(_kUseApi)) {
      runtimeUseApi = prefs.getBool(_kUseApi);
    }
    final savedBase = prefs.getString(_kApiBase)?.trim();
    if (savedBase != null && savedBase.isNotEmpty) {
      runtimeApiBaseUrl = savedBase;
    }
    if (prefs.containsKey(_kAutoRefreshSeconds)) {
      runtimeAutoRefreshSeconds = prefs.getInt(_kAutoRefreshSeconds);
    } else if (prefs.containsKey(_kAutoRefreshMinutes)) {
      final minutes = prefs.getInt(_kAutoRefreshMinutes) ?? 0;
      // Old UI used minutes (2/5/10/15). Convert once to seconds.
      runtimeAutoRefreshSeconds = minutes <= 0 ? 0 : minutes * 60;
      await prefs.setInt(_kAutoRefreshSeconds, runtimeAutoRefreshSeconds!);
      await prefs.remove(_kAutoRefreshMinutes);
    }
    // Legacy minute→second migration left 120–900s; UI max is 10s — force tick.
    final saved = runtimeAutoRefreshSeconds;
    if (saved != null && saved > 10) {
      runtimeAutoRefreshSeconds = defaultAutoRefreshSeconds;
      await prefs.setInt(_kAutoRefreshSeconds, defaultAutoRefreshSeconds);
    }
  }

  static Future<void> setUseApi(bool enabled) async {
    runtimeUseApi = enabled;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool(_kUseApi, enabled);
  }

  static Future<void> setApiBaseUrl(String url) async {
    final trimmed = url.trim();
    if (trimmed.isEmpty) {
      runtimeApiBaseUrl = null;
      final prefs = await SharedPreferences.getInstance();
      await prefs.remove(_kApiBase);
      return;
    }
    runtimeApiBaseUrl = trimmed;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_kApiBase, trimmed);
  }

  static Future<void> setAutoRefreshSeconds(int seconds) async {
    final clamped = seconds < 0 ? 0 : seconds;
    runtimeAutoRefreshSeconds = clamped;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setInt(_kAutoRefreshSeconds, clamped);
    await prefs.remove(_kAutoRefreshMinutes);
  }
}

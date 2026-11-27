import 'package:flutter/foundation.dart';

import '../api/api_client.dart';
import '../api/lottery_api.dart';
import '../catalog/yiqicai_catalog.dart';
import '../mappers/draw_mapper.dart';
import '../models/lottery_models.dart';
import '../sources/fixture_loader.dart';
import '../../core/config/app_config.dart';

enum DataSourceKind { remote, fixtures }

/// App data access. Prefers REST ([AppConfig.apiBaseUrl]), falls back to assets.
class LotteryRepository extends ChangeNotifier {
  LotteryRepository._();

  static final LotteryRepository instance = LotteryRepository._();

  final FixtureLoader _fixtures = FixtureLoader();
  LotteryApi? _api;

  bool _ready = false;
  DataSourceKind _source = DataSourceKind.fixtures;
  String? _lastError;
  bool _reloading = false;

  List<LotteryGroup> _groups = const [];
  List<LotteryDraw> _latest = const [];
  Map<String, LotteryDraw> _latestByCode = const {};
  Map<String, List<dynamic>>? _historyRaw;
  bool _historyLoaded = false;
  final Map<String, List<LotteryDraw>> _historyCache = {};
  /// Per-code rows fetched from `/api/draws/{code}/history` when remote.
  final Map<String, List<dynamic>> _remoteHistoryRows = {};
  List<String> _homeFeaturedCodes = const [];
  List<NewsItem> _news = const [];
  List<ExpertPost> _experts = const [];
  List<AppModuleInfo> _modules = const [];
  List<LiveSession> _lives = const [];

  bool get isReady => _ready;
  bool get isReloading => _reloading;
  DataSourceKind get dataSource => _source;
  String? get lastError => _lastError;
  List<LotteryGroup> get groups => _groups;
  List<ExpertPost> get experts => _experts;
  List<AppModuleInfo> get modules => _modules;
  List<LiveSession> get lives => _lives;

  List<LotteryGroup> get groupsForUi {
    // 六合彩 is the product focus — surface it first everywhere.
    const preferred = ['六合彩', '低频彩', '极速彩', '快乐8', '时时彩', 'PK10'];
    final ranked = [..._groups]
      ..sort((a, b) {
        final ai = preferred.indexOf(a.name);
        final bi = preferred.indexOf(b.name);
        final av = ai < 0 ? 999 : ai;
        final bv = bi < 0 ? 999 : bi;
        if (av != bv) return av.compareTo(bv);
        return a.id.compareTo(b.id);
      });
    return ranked;
  }

  List<LotteryDraw> get latestDraws => _latest;
  List<NewsItem> get news => _news;
  List<String> get homeFeaturedCodes => _homeFeaturedCodes;

  LotteryApi get api {
    _api ??= LotteryApi(ApiClient());
    return _api!;
  }

  Future<void> init() async {
    if (_ready) return;
    await reload();
  }

  Future<void> reload() async {
    if (_reloading) return;
    _reloading = true;
    _historyCache.clear();
    _historyRaw = null;
    _historyLoaded = false;
    _remoteHistoryRows.clear();
    _lastError = null;
    // Recreate client so a changed API base URL takes effect.
    _api = null;

    var loaded = false;
    try {
      if (AppConfig.hasApiBase) {
        try {
          await _loadFromRemote();
          _source = DataSourceKind.remote;
          loaded = true;
        } catch (e) {
          _lastError = e.toString();
        }
      }

      if (!loaded) {
        await _loadFromFixtures();
        _source = DataSourceKind.fixtures;
      }
      _ready = true;
    } finally {
      _reloading = false;
      notifyListeners();
    }
  }

  /// Lightweight poll used by the 1s auto-tick — latest draws only.
  Future<void> refreshLatest() async {
    if (_reloading) return;
    if (!AppConfig.hasApiBase) return;
    _reloading = true;
    try {
      final latestDoc = await api.latest();
      _applyLatest(latestDoc);
      _source = DataSourceKind.remote;
      _lastError = null;
      _ready = true;
    } catch (e) {
      _lastError = e.toString();
    } finally {
      _reloading = false;
      notifyListeners();
    }
  }

  void clearCache() {
    _historyCache.clear();
    _historyRaw = null;
    _historyLoaded = false;
    _remoteHistoryRows.clear();
  }

  Future<void> _loadFromRemote() async {
    final catalog = await api.catalog();
    final latestDoc = await api.latest();
    final extras = await api.homeExtras();
    _applyCatalog(catalog);
    _applyLatest(latestDoc);
    _applyExtras(extras);
  }

  Future<void> _loadFromFixtures() async {
    final catalog = await _fixtures.catalog();
    final latestDoc = await _fixtures.latest();
    final extras = await _fixtures.homeExtras();
    _applyCatalog(catalog);
    _applyLatest(latestDoc);
    _applyExtras(extras);
  }

  void _applyCatalog(Map<String, dynamic> catalog) {
    _groups = [
      for (final g in (catalog['groups'] as List<dynamic>? ?? const []))
        LotteryGroup(
          id: (g['id'] as num).toInt(),
          name: g['name'] as String,
          games: [
            for (final game in (g['games'] as List<dynamic>? ?? const []))
              LotteryGameRef(
                code: game['code'] as String,
                name: game['name'] as String,
                type: game['type'] as String?,
              ),
          ],
        ),
    ];
    _homeFeaturedCodes = [
      for (final c in (catalog['homeFeaturedCodes'] as List<dynamic>? ?? const [])) c.toString(),
    ];
  }

  void _applyLatest(Map<String, dynamic> latestDoc) {
    _latest = [
      for (final raw in (latestDoc['items'] as List<dynamic>? ?? const []))
        DrawMapper.fromLatestJson(Map<String, dynamic>.from(raw as Map)),
    ];
    _latestByCode = {for (final d in _latest) d.code: d};
  }

  void _applyExtras(Map<String, dynamic> extras) {
    _news = [
      for (final n in (extras['news'] as List<dynamic>? ?? const []))
        NewsItem(
          id: (n['id'] ?? '').toString(),
          title: (n['title'] ?? '').toString(),
        ),
    ].where((n) => n.title.isNotEmpty).toList();

    _experts = [
      for (final e in (extras['experts'] as List<dynamic>? ?? const []))
        ExpertPost(
          id: (e['id'] ?? 0) is num ? (e['id'] as num).toInt() : int.tryParse('${e['id']}') ?? 0,
          author: (e['author'] ?? '').toString(),
          title: (e['title'] ?? '').toString(),
          summary: (e['summary'] ?? '').toString(),
          score: (e['score'] is num) ? (e['score'] as num).toInt() : int.tryParse('${e['score']}') ?? 80,
          gameCode: e['gameCode']?.toString() ?? e['game_code']?.toString(),
        ),
    ].where((e) => e.author.isNotEmpty || e.title.isNotEmpty).toList();

    _modules = [
      for (final m in (extras['modules'] as List<dynamic>? ?? const []))
        AppModuleInfo(
          id: (m['id'] ?? '').toString(),
          title: (m['title'] ?? '').toString(),
          icon: (m['icon'] ?? 'extension').toString(),
          ready: m['ready'] == true,
        ),
    ].where((m) => m.id.isNotEmpty).toList();

    _lives = [
      for (final L in (extras['lives'] as List<dynamic>? ?? const []))
        LiveSession(
          id: (L['id'] ?? 0) is num ? (L['id'] as num).toInt() : int.tryParse('${L['id']}') ?? 0,
          title: (L['title'] ?? '').toString(),
          host: (L['host'] ?? '').toString(),
          status: (L['status'] ?? 'upcoming').toString(),
          url: L['url']?.toString(),
          gameCode: L['gameCode']?.toString() ?? L['game_code']?.toString(),
        ),
    ].where((L) => L.title.isNotEmpty).toList();
  }

  Future<void> _ensureHistoryLoaded() async {
    if (_historyLoaded) return;
    if (_source == DataSourceKind.remote) {
      // Lazy per-code fetch; mark loaded so we don't pull the whole bundle.
      _historyLoaded = true;
      return;
    }
    final historyDoc = await _fixtures.historyBundle();
    _historyRaw = Map<String, List<dynamic>>.from(
      (historyDoc['items'] as Map<String, dynamic>? ?? const {}).map(
        (k, v) => MapEntry(k, List<dynamic>.from(v as List)),
      ),
    );
    _historyLoaded = true;
  }

  LotteryDraw? latestByCode(String code) => _latestByCode[code];

  List<LotteryDraw> latestByGroupId(int groupId) =>
      _latest.where((d) => d.groupId == groupId).toList();

  List<LotteryDraw> nationalLatest() => [
        for (final code in YiqicaiCatalog.nationalCodes)
          if (_latestByCode[code] != null) _enrich(_latestByCode[code]!),
      ];

  List<LotteryDraw> localLatest() {
    final locals = [
      for (final code in YiqicaiCatalog.localCodes)
        if (_latestByCode[code] != null) _enrich(_latestByCode[code]!),
    ];
    if (locals.isNotEmpty) return locals;
    return _latest
        .where(
          (d) =>
              !YiqicaiCatalog.nationalCodes.contains(d.code) &&
              (d.groupName == '低频彩' || d.groupName == '六合彩'),
        )
        .map(_enrich)
        .toList();
  }

  List<LotteryDraw> markSixLatest() => [
        for (final code in YiqicaiCatalog.markSixCodes)
          if (_latestByCode[code] != null) _enrich(_latestByCode[code]!),
      ];

  List<LotteryDraw> featuredLatest({int limit = 12}) {
    // Client priority: 六合彩 ahead of traditional mainland draws.
    final markSix = markSixLatest();
    if (markSix.isNotEmpty) return markSix.take(limit).toList();
    final out = <LotteryDraw>[];
    for (final code in [...YiqicaiCatalog.markSixCodes, ..._homeFeaturedCodes]) {
      final d = _latestByCode[code];
      if (d == null) continue;
      if (out.any((e) => e.code == d.code)) continue;
      out.add(_enrich(d));
      if (out.length >= limit) break;
    }
    if (out.isEmpty) {
      final national = nationalLatest();
      if (national.isNotEmpty) return national.take(limit).toList();
      return _latest.take(limit).map(_enrich).toList();
    }
    return out;
  }

  LotteryDraw _enrich(LotteryDraw draw) {
    final prizes = draw.prizes.isNotEmpty ? draw.prizes : YiqicaiCatalog.samplePrizes(draw.code);
    final schedule = draw.scheduleHint ?? YiqicaiCatalog.schedules[draw.code];
    final name = YiqicaiCatalog.shortNames[draw.code] ?? draw.name;
    if (identical(prizes, draw.prizes) && schedule == draw.scheduleHint && name == draw.name) {
      return draw;
    }
    return LotteryDraw(
      id: draw.id,
      name: name,
      issue: draw.issue,
      drawTime: draw.drawTime,
      numbers: draw.numbers,
      groupId: draw.groupId,
      groupName: draw.groupName,
      type: draw.type,
      icon: draw.icon,
      nextSeries: draw.nextSeries,
      nextDate: draw.nextDate,
      scheduleHint: schedule,
      firstPrizeCount: draw.firstPrizeCount,
      prizePool: draw.prizePool,
      sales: draw.sales,
      prizes: prizes,
      source: draw.source,
    );
  }

  List<LotteryDraw> historyFor(String code, {int limit = 60}) {
    final cached = _historyCache[code];
    if (cached != null) return cached.take(limit).toList();

    final template = _latestByCode[code];
    final rows = _remoteHistoryRows[code] ?? _historyRaw?[code];
    if (template == null) return const [];
    final enriched = _enrich(template);
    if (rows == null || rows.isEmpty) return [enriched];

    final mapped = [
      for (final row in rows)
        DrawMapper.fromHistoryJson(
          json: Map<String, dynamic>.from(row as Map),
          template: enriched,
        ),
    ];
    _historyCache[code] = mapped;
    return mapped.take(limit).toList();
  }

  Future<List<LotteryDraw>> historyForAsync(String code, {int limit = 60}) async {
    await _ensureHistoryLoaded();
    if (_source == DataSourceKind.remote && !_remoteHistoryRows.containsKey(code)) {
      try {
        final doc = await api.history(code, limit: limit);
        _remoteHistoryRows[code] = List<dynamic>.from(doc['items'] as List? ?? const []);
      } catch (_) {
        // Fall back to bundled history for this code.
        if (_historyRaw == null) {
          final historyDoc = await _fixtures.historyBundle();
          _historyRaw = Map<String, List<dynamic>>.from(
            (historyDoc['items'] as Map<String, dynamic>? ?? const {}).map(
              (k, v) => MapEntry(k, List<dynamic>.from(v as List)),
            ),
          );
        }
      }
    }
    return historyFor(code, limit: limit);
  }

  List<String> chipNames() {
    return [
      for (final code in YiqicaiCatalog.nationalCodes)
        if (_latestByCode[code] != null)
          YiqicaiCatalog.shortNames[code] ?? _latestByCode[code]!.name,
    ];
  }

  LotteryDraw? findByChipName(String name) {
    for (final code in YiqicaiCatalog.nationalCodes) {
      final d = _latestByCode[code];
      if (d == null) continue;
      final short = YiqicaiCatalog.shortNames[code] ?? d.name;
      if (d.name == name || short == name) return _enrich(d);
    }
    for (final d in _latest) {
      final short = YiqicaiCatalog.shortNames[d.code] ?? d.name;
      if (d.name == name || short == name) return _enrich(d);
    }
    return null;
  }
}

import '../models/lottery_models.dart';

enum TrendPool { all, red, blue }

class NumberStat {
  const NumberStat({
    required this.label,
    required this.hits,
    required this.omission,
    required this.pool,
  });

  final String label;
  final int hits;
  final int omission;
  final BallColor pool;
}

class TrendStats {
  TrendStats._({
    required this.draws,
    required this.redStats,
    required this.blueStats,
    required this.oddEvenRecent,
    required this.bigSmallRecent,
  });

  final List<LotteryDraw> draws;
  final List<NumberStat> redStats;
  final List<NumberStat> blueStats;
  final List<({int odd, int even})> oddEvenRecent;
  final List<({int big, int small})> bigSmallRecent;

  factory TrendStats.fromHistory(List<LotteryDraw> history, {required String code}) {
    final draws = history;
    final redRange = _redRange(code);
    final blueRange = _blueRange(code);
    final threshold = _bigThreshold(code);

    final redHits = {for (final n in redRange) n: 0};
    final blueHits = {for (final n in blueRange) n: 0};
    final redOmit = {for (final n in redRange) n: draws.length};
    final blueOmit = {for (final n in blueRange) n: draws.length};

    final oddEven = <({int odd, int even})>[];
    final bigSmall = <({int big, int small})>[];

    for (var i = 0; i < draws.length; i++) {
      final draw = draws[i];
      var odd = 0;
      var even = 0;
      var big = 0;
      var small = 0;

      for (final ball in draw.numbers) {
        final raw = int.tryParse(ball.value);
        if (raw == null) continue;
        final label = _labelFor(code, raw, ball.color);
        final mapHits = ball.color == BallColor.blue ? blueHits : redHits;
        final mapOmit = ball.color == BallColor.blue ? blueOmit : redOmit;
        if (mapHits.containsKey(label)) {
          mapHits[label] = mapHits[label]! + 1;
          if (mapOmit[label] == draws.length) {
            mapOmit[label] = i;
          }
        }
        if (ball.color == BallColor.red || blueRange.isEmpty) {
          if (raw.isOdd) {
            odd++;
          } else {
            even++;
          }
          if (raw >= threshold) {
            big++;
          } else {
            small++;
          }
        }
      }
      oddEven.add((odd: odd, even: even));
      bigSmall.add((big: big, small: small));
    }

    List<NumberStat> toStats(Map<String, int> hits, Map<String, int> omit, BallColor pool) {
      return [
        for (final e in hits.entries)
          NumberStat(
            label: e.key,
            hits: e.value,
            omission: omit[e.key] ?? draws.length,
            pool: pool,
          ),
      ];
    }

    return TrendStats._(
      draws: draws,
      redStats: toStats(redHits, redOmit, BallColor.red),
      blueStats: toStats(blueHits, blueOmit, BallColor.blue),
      oddEvenRecent: oddEven,
      bigSmallRecent: bigSmall,
    );
  }

  List<NumberStat> poolStats(TrendPool pool) {
    switch (pool) {
      case TrendPool.blue:
        return blueStats;
      case TrendPool.red:
        return redStats;
      case TrendPool.all:
        return [...redStats, ...blueStats];
    }
  }

  static List<String> _redRange(String code) {
    switch (code) {
      case 'FCSSQ':
        return [for (var i = 1; i <= 33; i++) i.toString().padLeft(2, '0')];
      case 'CJDLT':
        return [for (var i = 1; i <= 35; i++) i.toString().padLeft(2, '0')];
      case 'FCKL8':
        return [for (var i = 1; i <= 80; i++) i.toString().padLeft(2, '0')];
      case 'FC3D':
      case 'TCP3P5':
      case 'QXC':
        return [for (var i = 0; i <= 9; i++) '$i'];
      default:
        return [for (var i = 1; i <= 33; i++) i.toString().padLeft(2, '0')];
    }
  }

  static List<String> _blueRange(String code) {
    switch (code) {
      case 'FCSSQ':
        return [for (var i = 1; i <= 16; i++) i.toString().padLeft(2, '0')];
      case 'CJDLT':
        return [for (var i = 1; i <= 12; i++) i.toString().padLeft(2, '0')];
      case 'QXC':
        return [for (var i = 0; i <= 9; i++) '$i'];
      default:
        return const [];
    }
  }

  static int _bigThreshold(String code) {
    switch (code) {
      case 'FCSSQ':
        return 17;
      case 'CJDLT':
        return 18;
      case 'FCKL8':
        return 41;
      case 'FC3D':
      case 'TCP3P5':
      case 'QXC':
        return 5;
      default:
        return 17;
    }
  }

  static String _labelFor(String code, int raw, BallColor color) {
    final pad = code == 'FC3D' || code == 'TCP3P5' || code == 'QXC';
    if (pad) return '$raw';
    return raw.toString().padLeft(2, '0');
  }

  static TrendPool poolForTool(String tool) {
    if (tool.contains('蓝') || tool.contains('后区')) return TrendPool.blue;
    if (tool.contains('红') || tool.contains('前区')) return TrendPool.red;
    return TrendPool.all;
  }
}

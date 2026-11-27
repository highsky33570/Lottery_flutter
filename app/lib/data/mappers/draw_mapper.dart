import '../models/lottery_models.dart';

/// Shared parsing rules for scrape/API number strings → UI balls.
abstract final class DrawMapper {
  static List<LotteryBallNumber> parseNumbers({
    required String numbers,
    required String code,
    String? type,
  }) {
    final parts = numbers
        .split(RegExp(r'[,，\s]+'))
        .map((e) => e.trim())
        .where((e) => e.isNotEmpty)
        .toList();
    if (parts.isEmpty) return const [];

    final blueCount = _blueTailCount(code: code, type: type, length: parts.length);
    final splitAt = parts.length - blueCount;
    return [
      for (var i = 0; i < parts.length; i++)
        LotteryBallNumber(
          _padBall(parts[i], code: code, type: type),
          color: i >= splitAt ? BallColor.blue : BallColor.red,
        ),
    ];
  }

  static String formatIssue(String series) {
    final s = series.trim();
    if (s.isEmpty) return s;
    return s.endsWith('期') ? s : '$s期';
  }

  /// Formats like yiqicai: `2026-11-19 21:15:00` (device local / China UTC+8 from Z).
  static String formatDrawTime(String? winTimeIso, {int? dateYmd, bool withWeekday = false}) {
    final dt = _parseTime(winTimeIso);
    if (dt != null) {
      final local = dt.toLocal();
      final y = local.year.toString().padLeft(4, '0');
      final m = local.month.toString().padLeft(2, '0');
      final d = local.day.toString().padLeft(2, '0');
      final hh = local.hour.toString().padLeft(2, '0');
      final mm = local.minute.toString().padLeft(2, '0');
      final ss = local.second.toString().padLeft(2, '0');
      final stamp = '$y-$m-$d $hh:$mm:$ss';
      if (!withWeekday) return stamp;
      const weeks = ['一', '二', '三', '四', '五', '六', '日'];
      return '$stamp (${weeks[local.weekday - 1]})';
    }
    if (dateYmd != null && dateYmd >= 10000101) {
      final s = dateYmd.toString();
      return '${s.substring(0, 4)}-${s.substring(4, 6)}-${s.substring(6, 8)}';
    }
    return winTimeIso ?? '';
  }

  /// China-local weekdays (Mon=1 … Sun=7) used when API omits winTime.
  static const _drawWeekdays = <String, Set<int>>{
    'FCSSQ': {2, 4, 7},
    'CJDLT': {1, 3, 6},
    'QXC': {2, 5, 7},
    'FC3D': {1, 2, 3, 4, 5, 6, 7},
    'FCKL8': {1, 2, 3, 4, 5, 6, 7},
    'TCP3P5': {1, 2, 3, 4, 5, 6, 7},
    'QLC': {1, 3, 5},
    'HK6': {2, 4, 6},
  };

  static LotteryDraw fromLatestJson(Map<String, dynamic> json) {
    final code = (json['code'] ?? '').toString();
    final type = json['type']?.toString();
    final numbers = (json['numbers'] ?? '').toString();
    final nextDate = json['nextDate']?.toString();
    var winTime = json['winTime']?.toString();
    var dateYmd = (json['date'] as num?)?.toInt();
    if ((winTime == null || winTime.isEmpty) && (dateYmd == null || dateYmd < 10000101)) {
      final inferred = _inferWinFromNext(code, nextDate);
      winTime = inferred.$1;
      dateYmd = inferred.$2;
    }
    return LotteryDraw(
      id: code,
      name: (json['name'] ?? code).toString(),
      issue: formatIssue((json['series'] ?? '').toString()),
      drawTime: formatDrawTime(winTime, dateYmd: dateYmd),
      numbers: parseNumbers(numbers: numbers, code: code, type: type),
      groupId: (json['groupId'] as num?)?.toInt() ?? 0,
      groupName: (json['groupName'] ?? '').toString(),
      type: type,
      icon: json['icon']?.toString(),
      nextSeries: json['nextSeries']?.toString(),
      nextDate: nextDate,
      scheduleHint: _nextHint(json['nextSeries']?.toString(), nextDate),
      source: '278250',
    );
  }

  static (String?, int?) _inferWinFromNext(String code, String? nextDate) {
    final days = _drawWeekdays[code];
    if (days == null || nextDate == null || nextDate.isEmpty) return (null, null);
    final nxt = DateTime.tryParse(nextDate);
    if (nxt == null) return (null, null);
    final utcNext = nxt.toUtc();
    var day = utcNext.subtract(const Duration(days: 1));
    for (var i = 0; i < 16; i++) {
      final candidate = DateTime.utc(
        day.year,
        day.month,
        day.day,
        utcNext.hour,
        utcNext.minute,
        utcNext.second,
      );
      final china = candidate.add(const Duration(hours: 8));
      if (days.contains(china.weekday) && candidate.isBefore(utcNext)) {
        final iso =
            '${candidate.year.toString().padLeft(4, '0')}-'
            '${candidate.month.toString().padLeft(2, '0')}-'
            '${candidate.day.toString().padLeft(2, '0')}T'
            '${candidate.hour.toString().padLeft(2, '0')}:'
            '${candidate.minute.toString().padLeft(2, '0')}:'
            '${candidate.second.toString().padLeft(2, '0')}.000Z';
        final ymd = china.year * 10000 + china.month * 100 + china.day;
        return (iso, ymd);
      }
      day = day.subtract(const Duration(days: 1));
    }
    return (null, null);
  }

  /// latest.json items do not include winTime — patch drawTime from optional override.
  static LotteryDraw withDrawTime(LotteryDraw draw, String? winTimeIso, {int? dateYmd}) {
    final formatted = formatDrawTime(winTimeIso, dateYmd: dateYmd);
    if (formatted.isEmpty) return draw;
    return LotteryDraw(
      id: draw.id,
      name: draw.name,
      issue: draw.issue,
      drawTime: formatted,
      numbers: draw.numbers,
      groupId: draw.groupId,
      groupName: draw.groupName,
      type: draw.type,
      icon: draw.icon,
      nextSeries: draw.nextSeries,
      nextDate: draw.nextDate,
      scheduleHint: draw.scheduleHint,
      firstPrizeCount: draw.firstPrizeCount,
      prizePool: draw.prizePool,
      sales: draw.sales,
      prizes: draw.prizes,
      source: draw.source,
    );
  }

  static LotteryDraw fromHistoryJson({
    required Map<String, dynamic> json,
    required LotteryDraw template,
  }) {
    final series = (json['series'] ?? '').toString();
    final numbers = (json['numbers'] ?? '').toString();
    return LotteryDraw(
      id: template.id,
      name: template.name,
      issue: formatIssue(series),
      drawTime: formatDrawTime(json['winTime']?.toString(), dateYmd: (json['date'] as num?)?.toInt()),
      numbers: parseNumbers(numbers: numbers, code: template.code, type: template.type),
      groupId: template.groupId,
      groupName: template.groupName,
      type: template.type,
      icon: template.icon,
      source: template.source,
    );
  }

  static int _blueTailCount({
    required String code,
    required String? type,
    required int length,
  }) {
    switch (code) {
      case 'FCSSQ':
        return length >= 7 ? 1 : 0;
      case 'CJDLT':
        return length >= 7 ? 2 : 0;
      case 'QXC':
        return length >= 7 ? 1 : 0;
    }
    final t = (type ?? '').toUpperCase();
    if (t == 'LHC') return length >= 7 ? 1 : 0;
    return 0;
  }

  static String _padBall(String raw, {required String code, String? type}) {
    final t = (type ?? '').toUpperCase();
    // Keep single digits for 3D / SSC-style; pad 2 for lotto-style.
    if (code == 'FC3D' || code == 'TCP3P5' || t == 'SSC' || t == 'DPC' || t == 'PC28' || t == '7D') {
      return raw;
    }
    if (RegExp(r'^\d+$').hasMatch(raw) && raw.length == 1) {
      return raw.padLeft(2, '0');
    }
    return raw;
  }

  static DateTime? _parseTime(String? iso) {
    if (iso == null || iso.isEmpty) return null;
    return DateTime.tryParse(iso);
  }

  static String? _nextHint(String? nextSeries, String? nextDate) {
    if ((nextSeries == null || nextSeries.isEmpty) &&
        (nextDate == null || nextDate.isEmpty)) {
      return null;
    }
    final issue = (nextSeries == null || nextSeries.isEmpty)
        ? ''
        : formatIssue(nextSeries);
    final when = formatDrawTime(nextDate);
    if (issue.isEmpty) return when.isEmpty ? null : '下期开奖 $when';
    if (when.isEmpty) return '下期 $issue';
    return '下期 $issue · $when';
  }
}

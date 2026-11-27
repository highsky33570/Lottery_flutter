enum BallColor { red, blue }

class LotteryBallNumber {
  const LotteryBallNumber(this.value, {this.color = BallColor.red});

  final String value;
  final BallColor color;
}

class PrizeTier {
  const PrizeTier({
    required this.name,
    required this.condition,
    required this.winners,
    required this.amount,
  });

  final String name;
  final String condition;
  final String winners;
  final String amount;
}

class LotteryGroup {
  const LotteryGroup({
    required this.id,
    required this.name,
    required this.games,
  });

  final int id;
  final String name;
  final List<LotteryGameRef> games;
}

class LotteryGameRef {
  const LotteryGameRef({
    required this.code,
    required this.name,
    this.type,
  });

  final String code;
  final String name;
  final String? type;
}

class LotteryDraw {
  const LotteryDraw({
    required this.id,
    required this.name,
    required this.issue,
    required this.drawTime,
    required this.numbers,
    required this.groupId,
    required this.groupName,
    this.type,
    this.icon,
    this.nextSeries,
    this.nextDate,
    this.scheduleHint,
    this.firstPrizeCount,
    this.prizePool,
    this.sales,
    this.prizes = const [],
    this.source = '278250',
  });

  /// Game code, e.g. FCSSQ.
  final String id;
  final String name;
  final String issue;
  final String drawTime;
  final List<LotteryBallNumber> numbers;
  final int groupId;
  final String groupName;
  final String? type;
  final String? icon;
  final String? nextSeries;
  final String? nextDate;
  final String? scheduleHint;
  final String? firstPrizeCount;
  final String? prizePool;
  final String? sales;
  final List<PrizeTier> prizes;
  final String source;

  String get code => id;
}

class TrendTool {
  const TrendTool({required this.title, required this.icon});

  final String title;
  final String icon;
}

class NewsItem {
  const NewsItem({required this.id, required this.title});

  final String id;
  final String title;
}

class ExpertPost {
  const ExpertPost({
    required this.id,
    required this.author,
    required this.title,
    this.summary = '',
    this.score = 80,
    this.gameCode,
  });

  final int id;
  final String author;
  final String title;
  final String summary;
  final int score;
  final String? gameCode;
}

class AppModuleInfo {
  const AppModuleInfo({
    required this.id,
    required this.title,
    this.icon = 'extension',
    this.ready = false,
  });

  final String id;
  final String title;
  final String icon;
  final bool ready;
}

class LiveSession {
  const LiveSession({
    required this.id,
    required this.title,
    this.host = '',
    this.status = 'upcoming',
    this.url,
    this.gameCode,
  });

  final int id;
  final String title;
  final String host;
  final String status; // upcoming | live | ended
  final String? url;
  final String? gameCode;

  bool get isLive => status == 'live';
}

import 'package:material_ui/material_ui.dart';

import '../models/lottery_models.dart';

/// Catalog mapping on top of 278250 scrape codes.
/// Client priority: 六合彩 first, traditional mainland draws secondary.
abstract final class YiqicaiCatalog {
  /// Primary product focus — Mark Six / 六合彩 family.
  static const markSixCodes = <String>[
    'HK6',
    'MOLHC',
    'NMOLHC',
    'TWLHC',
    'SGTOTOLHC',
    'JISULHC',
    'HELLHC',
    'TCGLHC',
    'TCSLHC',
  ];

  /// Traditional mainland games (secondary vs 六合彩).
  static const nationalCodes = <String>[
    'FCSSQ',
    'CJDLT',
    'FC3D',
    'FCKL8',
    'TCP3P5',
    'QXC',
  ];

  static const localCodes = <String>[
    'HK6',
    'MOLHC',
    'NMOLHC',
    'TWLHC',
    'SGTOTOLHC',
    'HN4D',
    'TW4D',
    'SG4D',
  ];

  static const shortNames = <String, String>{
    'HK6': '香港六合彩',
    'MOLHC': '澳门六合彩',
    'NMOLHC': '新澳门六合彩',
    'TWLHC': '台湾大乐透',
    'SGTOTOLHC': '新加坡多多',
    'JISULHC': '极速六合彩',
    'HELLHC': 'Hi六合彩',
    'TCGLHC': '天成六合彩',
    'TCSLHC': '水瓶六合彩',
    'FCSSQ': '双色球',
    'CJDLT': '大乐透',
    'FC3D': '福彩3D',
    'FCKL8': '快乐8',
    'TCP3P5': '排列5',
    'QXC': '七星彩',
    'HN4D': '海南四星彩',
    'TW4D': '台湾四星彩',
    'SG4D': '新加坡万字票',
  };

  static const schedules = <String, String>{
    'FCSSQ': '每周二、四、日 21:15 开奖',
    'CJDLT': '每周一、三、六 21:25 开奖',
    'FC3D': '每日 21:15 开奖',
    'FCKL8': '每日 21:30 开奖',
    'TCP3P5': '每日 21:30 开奖',
    'QXC': '每周二、五、日 21:25 开奖',
  };

  /// Demo stats for detail hero (scrape has no prize-pool fields).
  static ({String first, String pool, String sales})? sampleStats(String code) {
    switch (code) {
      case 'FCSSQ':
        return (first: '6注', pool: '8.12亿', sales: '3.45亿');
      case 'CJDLT':
        return (first: '8注', pool: '7.31亿', sales: '3.23亿');
      case 'FC3D':
        return (first: '—', pool: '—', sales: '—');
      default:
        return null;
    }
  }

  /// Screenshot-style prize tables (scrape has no prize tiers; marked as 样例 in UI).
  static List<PrizeTier> samplePrizes(String code) {
    switch (code) {
      case 'FCSSQ':
        return const [
          PrizeTier(name: '一等奖', condition: '6+1', winners: '6', amount: '5,000,000'),
          PrizeTier(name: '二等奖', condition: '6+0', winners: '98', amount: '168,420'),
          PrizeTier(name: '三等奖', condition: '5+1', winners: '1,204', amount: '3,000'),
          PrizeTier(name: '四等奖', condition: '5+0 / 4+1', winners: '58,210', amount: '200'),
          PrizeTier(name: '五等奖', condition: '4+0 / 3+1', winners: '812,004', amount: '10'),
          PrizeTier(name: '六等奖', condition: '2+1 / 1+1 / 0+1', winners: '6,120,331', amount: '5'),
        ];
      case 'CJDLT':
        return const [
          PrizeTier(name: '一等奖', condition: '5+2', winners: '8', amount: '6,352,665'),
          PrizeTier(name: '一等奖追加', condition: '5+2', winners: '4', amount: '5,082,132'),
          PrizeTier(name: '二等奖', condition: '5+1', winners: '139', amount: '82,140'),
          PrizeTier(name: '二等奖追加', condition: '5+1', winners: '56', amount: '49,284'),
          PrizeTier(name: '三等奖', condition: '5+0', winners: '1,506', amount: '10,000'),
          PrizeTier(name: '四等奖', condition: '4+2', winners: '3,214', amount: '3,000'),
          PrizeTier(name: '五等奖', condition: '4+1', winners: '77,793', amount: '300'),
          PrizeTier(name: '六等奖', condition: '3+2', winners: '120,441', amount: '200'),
          PrizeTier(name: '七等奖', condition: '4+0', winners: '310,220', amount: '100'),
          PrizeTier(name: '八等奖', condition: '3+1 / 2+2', winners: '2,104,550', amount: '15'),
          PrizeTier(name: '九等奖', condition: '3+0 / 1+2 / 2+1 / 0+2', winners: '18,220,110', amount: '5'),
        ];
      case 'FC3D':
        return const [
          PrizeTier(name: '直选', condition: '定位全中', winners: '—', amount: '1,040'),
          PrizeTier(name: '组三', condition: '组三形态', winners: '—', amount: '346'),
          PrizeTier(name: '组六', condition: '组六形态', winners: '—', amount: '173'),
        ];
      default:
        return const [];
    }
  }

  static List<String> trendTools(String code) {
    return trendToolsByCode[code] ??
        const ['基本走势', '历史开奖', '冷热分析', '遗漏走势', '奇偶分析', '大小分析', '和值走势', '玩法规则'];
  }

  static const trendToolsByCode = <String, List<String>>{
    'FCSSQ': [
      '基本走势',
      '红球走势',
      '蓝球走势',
      '红球大小',
      '红球奇偶',
      '红球和值',
      '红球跨度',
      '蓝球大小',
      '蓝球奇偶',
      '历史同期',
      '遗漏分析',
      '杀号定胆',
    ],
    'CJDLT': [
      '基本走势',
      '前区走势',
      '后区走势',
      '前区大小',
      '前区奇偶',
      '前区和值',
      '前区跨度',
      '后区大小',
      '后区奇偶',
      '历史同期',
      '遗漏分析',
      '杀号定胆',
    ],
    'FC3D': [
      '基本走势',
      '试机号',
      '和值走势',
      '跨度走势',
      '奇偶走势',
      '大小走势',
      '012路',
      '组选走势',
      '定位走势',
      '历史同期',
      '遗漏分析',
      '杀号定胆',
    ],
    'FCKL8': [
      '基本走势',
      '冷热分析',
      '奇偶走势',
      '大小走势',
      '和值走势',
      '跨度走势',
      '区段走势',
      '行列走势',
      '历史同期',
      '遗漏分析',
    ],
    'TCP3P5': [
      '基本走势',
      '和值走势',
      '跨度走势',
      '奇偶走势',
      '大小走势',
      '定位走势',
      '历史同期',
      '遗漏分析',
    ],
    'QXC': [
      '基本走势',
      '和值走势',
      '奇偶走势',
      '大小走势',
      '定位走势',
      '历史同期',
      '遗漏分析',
    ],
  };

  static const moduleEntries = <ModuleEntry>[
    ModuleEntry(id: 'rules', title: '玩法规则', icon: Icons.menu_book_outlined, ready: true),
    ModuleEntry(id: 'boot', title: '开机号', icon: Icons.pin_outlined, ready: true),
    ModuleEntry(id: 'master', title: '大师方案', icon: Icons.workspace_premium_outlined, ready: true),
    ModuleEntry(id: 'share', title: '幸运晒票', icon: Icons.photo_library_outlined, ready: false),
    ModuleEntry(id: 'expert', title: '专家推荐', icon: Icons.military_tech_outlined, ready: true),
    ModuleEntry(id: 'topic', title: '专家专题', icon: Icons.auto_stories_outlined, ready: true),
    ModuleEntry(id: 'live', title: '选号直播', icon: Icons.live_tv_outlined, ready: true),
    ModuleEntry(id: 'replay', title: '出球回放', icon: Icons.videocam_outlined, ready: true),
  ];

  static String displayName(LotteryDraw draw) => shortNames[draw.code] ?? draw.name;
}

class ModuleEntry {
  const ModuleEntry({
    required this.id,
    required this.title,
    required this.icon,
    required this.ready,
  });

  final String id;
  final String title;
  final IconData icon;
  final bool ready;
}

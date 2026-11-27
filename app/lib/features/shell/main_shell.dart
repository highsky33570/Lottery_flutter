import 'dart:async';

import 'package:material_ui/material_ui.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';

import '../../core/config/app_config.dart';
import '../../core/theme/app_colors.dart';
import '../../data/repositories/lottery_repository.dart';
import '../home/home_page.dart';
import '../mine/mine_page.dart';
import '../results/results_page.dart';
import '../trends/trends_page.dart';
import 'shell_tab_scope.dart';

class MainShell extends StatefulWidget {
  const MainShell({super.key});

  @override
  State<MainShell> createState() => _MainShellState();
}

class _MainShellState extends State<MainShell> with WidgetsBindingObserver {
  int _index = 0;
  Timer? _autoRefresh;

  final _pages = const [
    HomePage(),
    ResultsPage(),
    TrendsPage(),
    MinePage(),
  ];

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    LotteryRepository.instance.addListener(_onRepoChanged);
    _restartAutoRefresh();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _autoRefresh?.cancel();
    LotteryRepository.instance.removeListener(_onRepoChanged);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) {
      _restartAutoRefresh();
      if (AppConfig.autoRefreshEnabled) {
        unawaited(LotteryRepository.instance.refreshLatest());
      }
    } else if (state == AppLifecycleState.paused) {
      _autoRefresh?.cancel();
      _autoRefresh = null;
    }
  }

  void _onRepoChanged() {
    if (mounted) setState(() {});
  }

  void _restartAutoRefresh() {
    _autoRefresh?.cancel();
    _autoRefresh = null;
    if (!AppConfig.autoRefreshEnabled) return;
    final seconds = AppConfig.autoRefreshSeconds.clamp(1, 60);
    // Kick immediately so the first tick isn't delayed by a full interval.
    unawaited(LotteryRepository.instance.refreshLatest());
    _autoRefresh = Timer.periodic(Duration(seconds: seconds), (_) {
      if (!AppConfig.autoRefreshEnabled) return;
      unawaited(LotteryRepository.instance.refreshLatest());
    });
  }

  void _selectTab(int i) {
    if (i < 0 || i >= _pages.length) return;
    setState(() => _index = i);
  }

  @override
  Widget build(BuildContext context) {
    return ShellTabScope(
      selectTab: _selectTab,
      restartAutoRefresh: _restartAutoRefresh,
      child: Scaffold(
        body: IndexedStack(index: _index, children: _pages),
        bottomNavigationBar: Container(
          decoration: BoxDecoration(
            color: Colors.white,
            border: const Border(top: BorderSide(color: AppColors.border)),
            boxShadow: [
              BoxShadow(
                color: Colors.black.withValues(alpha: 0.06),
                blurRadius: 10,
                offset: const Offset(0, -2),
              ),
            ],
          ),
          child: BottomNavigationBar(
            currentIndex: _index,
            onTap: _selectTab,
            items: [
              BottomNavigationBarItem(
                icon: Icon(Icons.home_outlined, size: 22.sp),
                activeIcon: Icon(Icons.home, size: 22.sp),
                label: '首页',
              ),
              BottomNavigationBarItem(
                icon: Icon(Icons.emoji_events_outlined, size: 22.sp),
                activeIcon: Icon(Icons.emoji_events, size: 22.sp),
                label: '开奖',
              ),
              BottomNavigationBarItem(
                icon: Icon(Icons.show_chart_outlined, size: 22.sp),
                activeIcon: Icon(Icons.show_chart, size: 22.sp),
                label: '走势',
              ),
              BottomNavigationBarItem(
                icon: Icon(Icons.person_outline, size: 22.sp),
                activeIcon: Icon(Icons.person, size: 22.sp),
                label: '我的',
              ),
            ],
          ),
        ),
      ),
    );
  }
}

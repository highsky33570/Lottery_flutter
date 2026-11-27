import 'package:material_ui/material_ui.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';

import '../../core/config/app_config.dart';
import '../../core/theme/app_colors.dart';
import '../../data/catalog/yiqicai_catalog.dart';
import '../../data/repositories/lottery_repository.dart';
import '../common/module_router.dart';
import '../common/placeholder_page.dart';
import '../shell/shell_tab_scope.dart';

class MinePage extends StatefulWidget {
  const MinePage({super.key});

  @override
  State<MinePage> createState() => _MinePageState();
}

class _MinePageState extends State<MinePage> {
  bool _busy = false;

  static const _iconById = <String, IconData>{
    'rules': Icons.menu_book_outlined,
    'boot': Icons.pin_outlined,
    'master': Icons.workspace_premium_outlined,
    'share': Icons.photo_library_outlined,
    'expert': Icons.military_tech_outlined,
    'topic': Icons.auto_stories_outlined,
    'live': Icons.live_tv_outlined,
    'replay': Icons.videocam_outlined,
  };

  List<({String id, String title, IconData icon, bool ready})> _moduleEntries(
    LotteryRepository repo,
  ) {
    if (repo.modules.isNotEmpty) {
      return [
        for (final m in repo.modules)
          (
            id: m.id,
            title: m.title,
            icon: _iconById[m.id] ?? Icons.extension_outlined,
            ready: m.ready,
          ),
      ];
    }
    return [
      for (final e in YiqicaiCatalog.moduleEntries)
        (id: e.id, title: e.title, icon: e.icon, ready: e.ready),
    ];
  }

  Future<void> _reloadAndNotify({required bool enabledHint}) async {
    setState(() => _busy = true);
    final messenger = ScaffoldMessenger.of(context);
    await LotteryRepository.instance.reload();
    if (!mounted) return;
    setState(() => _busy = false);
    final remote = LotteryRepository.instance.dataSource == DataSourceKind.remote;
    messenger.showSnackBar(
      SnackBar(
        content: Text(
          remote
              ? '已连接接口 ${AppConfig.apiBaseUrl}'
              : (enabledHint ? '接口不可用，仍使用本地数据' : '已切换为本地 fixtures'),
        ),
      ),
    );
  }

  Future<void> _toggleApi(bool enabled) async {
    await AppConfig.setUseApi(enabled);
    if (!mounted) return;
    setState(() {});
    ShellTabScope.refreshTimer(context);
    await _reloadAndNotify(enabledHint: enabled);
  }

  Future<void> _setAutoRefresh(int seconds) async {
    await AppConfig.setAutoRefreshSeconds(seconds);
    if (!mounted) return;
    setState(() {});
    ShellTabScope.refreshTimer(context);
    final messenger = ScaffoldMessenger.of(context);
    messenger.showSnackBar(
      SnackBar(
        content: Text(
          seconds <= 0
              ? '已关闭自动刷新'
              : (AppConfig.useApi
                  ? '自动刷新：每 $seconds 秒'
                  : '已保存；开启「使用接口数据」后生效'),
        ),
      ),
    );
  }

  Future<void> _editApiBase() async {
    final previous = AppConfig.apiBaseUrl;
    final controller = TextEditingController(text: previous);
    final result = await showDialog<String>(
      context: context,
      builder: (ctx) {
        return AlertDialog(
          title: const Text('接口地址'),
          content: TextField(
            controller: controller,
            autofocus: true,
            keyboardType: TextInputType.url,
            decoration: const InputDecoration(
              hintText: 'http://127.0.0.1:8787',
              helperText: 'LDPlayer 用 127.0.0.1 + adb reverse',
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.pop(ctx),
              child: const Text('取消'),
            ),
            TextButton(
              onPressed: () => Navigator.pop(ctx, AppConfig.defaultApiBaseUrl),
              child: const Text('恢复默认'),
            ),
            TextButton(
              onPressed: () => Navigator.pop(ctx, controller.text.trim()),
              child: const Text('保存'),
            ),
          ],
        );
      },
    );
    controller.dispose();
    if (result == null || !mounted) return;

    final next = result.trim();
    if (next.isEmpty) return;

    await AppConfig.setApiBaseUrl(next);
    if (!mounted) return;
    setState(() {});
    if (next == previous) return;
    await _reloadAndNotify(enabledHint: AppConfig.useApi);
  }

  @override
  Widget build(BuildContext context) {
    final repo = LotteryRepository.instance;
    final src = repo.dataSource == DataSourceKind.remote ? 'API' : '本地fixtures';

    return Scaffold(
      appBar: AppBar(title: const Text('我的')),
      body: ListView(
        padding: EdgeInsets.fromLTRB(12.w, 12.h, 12.w, 24.h),
        children: [
          Container(
            padding: EdgeInsets.all(16.w),
            decoration: BoxDecoration(
              gradient: const LinearGradient(
                colors: [Color(0xFFE60012), Color(0xFFFF5A5A)],
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
              ),
              borderRadius: BorderRadius.circular(12.r),
            ),
            child: Row(
              children: [
                CircleAvatar(
                  radius: 24.r,
                  backgroundColor: Colors.white.withValues(alpha: 0.2),
                  child: Icon(Icons.person, color: Colors.white, size: 28.sp),
                ),
                SizedBox(width: 12.w),
                Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '开奖访客',
                      style: TextStyle(
                        color: Colors.white,
                        fontSize: 16.sp,
                        fontWeight: FontWeight.w700,
                      ),
                    ),
                    SizedBox(height: 4.h),
                    Text(
                      '一起开奖 · 本地开奖数据',
                      style: TextStyle(color: Colors.white70, fontSize: 12.sp),
                    ),
                  ],
                ),
              ],
            ),
          ),
          SizedBox(height: 12.h),
          _Group(
            children: [
              for (final e in _moduleEntries(repo))
                _Tile(
                  icon: e.icon,
                  title: e.title,
                  trailing: e.ready ? null : '即将上线',
                  onTap: () => openModule(context, e.id, e.title),
                ),
            ],
          ),
          SizedBox(height: 10.h),
          _Group(
            children: [
              SwitchListTile(
                secondary: Icon(Icons.cloud_outlined, color: AppColors.primary, size: 22.sp),
                title: Text('使用接口数据', style: TextStyle(fontSize: 14.sp)),
                subtitle: Text(
                  AppConfig.apiBaseUrl,
                  style: TextStyle(fontSize: 11.sp, color: AppColors.textMuted),
                ),
                value: AppConfig.useApi,
                activeThumbColor: AppColors.primary,
                onChanged: _busy ? null : _toggleApi,
              ),
              _Tile(
                icon: Icons.link,
                title: '接口地址',
                trailing: '编辑',
                onTap: _busy ? null : _editApiBase,
              ),
              ListTile(
                leading: Icon(Icons.timer_outlined, color: AppColors.primary, size: 22.sp),
                title: Text('自动刷新', style: TextStyle(fontSize: 14.sp)),
                subtitle: Text(
                  AppConfig.autoRefreshSeconds <= 0
                      ? '已关闭'
                      : '每 ${AppConfig.autoRefreshSeconds} 秒（接口模式）',
                  style: TextStyle(fontSize: 11.sp, color: AppColors.textMuted),
                ),
                trailing: DropdownButton<int>(
                  value: const [0, 1, 2, 5, 10].contains(AppConfig.autoRefreshSeconds)
                      ? AppConfig.autoRefreshSeconds
                      : 1,
                  underline: const SizedBox.shrink(),
                  items: const [
                    DropdownMenuItem(value: 0, child: Text('关')),
                    DropdownMenuItem(value: 1, child: Text('1秒')),
                    DropdownMenuItem(value: 2, child: Text('2秒')),
                    DropdownMenuItem(value: 5, child: Text('5秒')),
                    DropdownMenuItem(value: 10, child: Text('10秒')),
                  ],
                  onChanged: _busy
                      ? null
                      : (v) {
                          if (v != null) _setAutoRefresh(v);
                        },
                ),
              ),
              _Tile(
                icon: Icons.notifications_none,
                title: '开奖提醒',
                trailing: '即将上线',
                onTap: () {
                  Navigator.of(context).push(
                    MaterialPageRoute(
                      builder: (_) => const PlaceholderPage(
                        title: '开奖提醒',
                        subtitle: '提醒推送需系统通知权限与后端，将在后续版本接入',
                      ),
                    ),
                  );
                },
              ),
              _Tile(
                icon: Icons.favorite_border,
                title: '我的收藏',
                trailing: '即将上线',
                onTap: () {
                  Navigator.of(context).push(
                    MaterialPageRoute(
                      builder: (_) => const PlaceholderPage(
                        title: '我的收藏',
                        subtitle: '收藏功能将在登录与云同步就绪后开放',
                      ),
                    ),
                  );
                },
              ),
              _Tile(
                icon: Icons.cached,
                title: '清除缓存',
                onTap: () {
                  LotteryRepository.instance.clearCache();
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(content: Text('已清除走势历史缓存')),
                  );
                },
              ),
              _Tile(
                icon: Icons.info_outline,
                title: '关于我们',
                onTap: () {
                  showAboutDialog(
                    context: context,
                    applicationName: '一起开奖',
                    applicationVersion: 'v1.0.0',
                    applicationLegalese: '开奖数据来自本地整理的开奖结果，仅供查阅。',
                    children: [
                      SizedBox(height: 12.h),
                      Text(
                        '界面参考一起彩风格的手机端信息架构。专家、直播、晒票等内容模块为演示壳层，待内容接口接入。',
                        style: TextStyle(fontSize: 13.sp, height: 1.4),
                      ),
                    ],
                  );
                },
              ),
            ],
          ),
          SizedBox(height: 20.h),
          Center(
            child: Text(
              '一起开奖 v1.0.0 · $src',
              style: TextStyle(fontSize: 12.sp, color: AppColors.textMuted),
            ),
          ),
        ],
      ),
    );
  }
}

class _Group extends StatelessWidget {
  const _Group({required this.children});

  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    return Material(
      color: Colors.white,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(10.r),
        side: const BorderSide(color: AppColors.border),
      ),
      clipBehavior: Clip.antiAlias,
      child: Column(children: children),
    );
  }
}

class _Tile extends StatelessWidget {
  const _Tile({
    required this.icon,
    required this.title,
    this.trailing,
    this.onTap,
  });

  final IconData icon;
  final String title;
  final String? trailing;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    return ListTile(
      leading: Icon(icon, color: AppColors.primary, size: 22.sp),
      title: Text(title, style: TextStyle(fontSize: 14.sp)),
      trailing: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          if (trailing != null)
            Text(trailing!, style: TextStyle(fontSize: 11.sp, color: AppColors.textMuted)),
          Icon(Icons.chevron_right, color: AppColors.textMuted, size: 20.sp),
        ],
      ),
      onTap: onTap,
    );
  }
}

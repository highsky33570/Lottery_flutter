import 'package:material_ui/material_ui.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';

import '../../core/theme/app_colors.dart';
import '../../data/catalog/yiqicai_catalog.dart';
import '../../data/models/lottery_models.dart';
import '../../data/repositories/lottery_repository.dart';

/// 选号直播 — driven by `/api/home/extras` lives (+ module ready flag).
class LiveShellPage extends StatelessWidget {
  const LiveShellPage({super.key, this.title = '选号直播'});

  final String title;

  static String _statusLabel(String status) {
    switch (status) {
      case 'live':
        return '直播中';
      case 'ended':
        return '已结束';
      default:
        return '即将开始';
    }
  }

  static Color _statusColor(String status) {
    switch (status) {
      case 'live':
        return AppColors.primary;
      case 'ended':
        return AppColors.textMuted;
      default:
        return const Color(0xFFE67E22);
    }
  }

  void _openSession(BuildContext context, LiveSession session) {
    final url = session.url?.trim();
    showDialog<void>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(session.title),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('状态：${_statusLabel(session.status)}'),
            if (session.host.isNotEmpty) ...[
              SizedBox(height: 6.h),
              Text('主持：${session.host}'),
            ],
            if (session.gameCode != null) ...[
              SizedBox(height: 6.h),
              Text(
                '彩种：${YiqicaiCatalog.shortNames[session.gameCode!] ?? session.gameCode}',
              ),
            ],
            SizedBox(height: 10.h),
            Text(
              (url == null || url.isEmpty)
                  ? '暂无外链。可在后台「选号直播」填写 url。'
                  : url,
              style: TextStyle(fontSize: 12.sp, color: AppColors.textSecondary),
            ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(ctx), child: const Text('关闭')),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final repo = LotteryRepository.instance;
    AppModuleInfo? module;
    for (final m in repo.modules) {
      if (m.id == 'live') {
        module = m;
        break;
      }
    }
    final lives = repo.lives;
    final ready = module?.ready ?? lives.isNotEmpty;

    return Scaffold(
      appBar: AppBar(title: Text(title)),
      body: ListView(
        padding: EdgeInsets.fromLTRB(12.w, 12.h, 12.w, 28.h),
        children: [
          Container(
            padding: EdgeInsets.all(14.w),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(12.r),
              gradient: const LinearGradient(
                colors: [Color(0xFFE60012), Color(0xFFFF7043)],
              ),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  title,
                  style: TextStyle(color: Colors.white, fontSize: 18.sp, fontWeight: FontWeight.w800),
                ),
                SizedBox(height: 6.h),
                Text(
                  ready
                      ? (lives.isEmpty ? '模块已开放 · 暂无场次，请到后台添加' : '后台场次 · ${lives.length} 场')
                      : '模块未开放 · 后台将「选号直播」设为 ready 后显示',
                  style: TextStyle(color: Colors.white70, fontSize: 12.sp),
                ),
              ],
            ),
          ),
          SizedBox(height: 14.h),
          if (!ready)
            Padding(
              padding: EdgeInsets.symmetric(vertical: 40.h),
              child: Center(
                child: Text('即将上线', style: TextStyle(fontSize: 14.sp, color: AppColors.textMuted)),
              ),
            )
          else if (lives.isEmpty)
            Padding(
              padding: EdgeInsets.symmetric(vertical: 40.h),
              child: Center(
                child: Text('暂无直播场次', style: TextStyle(fontSize: 14.sp, color: AppColors.textMuted)),
              ),
            )
          else
            for (final L in lives)
              InkWell(
                onTap: () => _openSession(context, L),
                borderRadius: BorderRadius.circular(12.r),
                child: Container(
                  margin: EdgeInsets.only(bottom: 10.h),
                  padding: EdgeInsets.all(12.w),
                  decoration: BoxDecoration(
                    color: Colors.white,
                    borderRadius: BorderRadius.circular(12.r),
                    border: Border.all(color: AppColors.border),
                    boxShadow: AppColors.cardShadow,
                  ),
                  child: Row(
                    children: [
                      Container(
                        width: 44.w,
                        height: 44.w,
                        decoration: BoxDecoration(
                          color: AppColors.primarySoft,
                          borderRadius: BorderRadius.circular(10.r),
                        ),
                        child: Icon(
                          L.isLive ? Icons.live_tv : Icons.videocam_outlined,
                          color: AppColors.primary,
                          size: 22.sp,
                        ),
                      ),
                      SizedBox(width: 12.w),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(L.title, style: TextStyle(fontSize: 14.sp, fontWeight: FontWeight.w700)),
                            SizedBox(height: 4.h),
                            Text(
                              [
                                if (L.host.isNotEmpty) L.host,
                                if (L.gameCode != null)
                                  YiqicaiCatalog.shortNames[L.gameCode!] ?? L.gameCode!,
                              ].join(' · '),
                              style: TextStyle(fontSize: 12.sp, color: AppColors.textSecondary),
                            ),
                          ],
                        ),
                      ),
                      Text(
                        _statusLabel(L.status),
                        style: TextStyle(
                          fontSize: 12.sp,
                          fontWeight: FontWeight.w700,
                          color: _statusColor(L.status),
                        ),
                      ),
                    ],
                  ),
                ),
              ),
        ],
      ),
    );
  }
}

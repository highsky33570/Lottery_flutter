import 'package:material_ui/material_ui.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';

import '../../core/theme/app_colors.dart';
import '../../data/catalog/yiqicai_catalog.dart';
import '../../data/models/lottery_models.dart';
import '../../data/repositories/lottery_repository.dart';
import '../../widgets/segment_toggle.dart';

/// 专家推荐 / 专题 — driven by `/api/home/extras` experts (fixtures fallback).
class ExpertShellPage extends StatefulWidget {
  const ExpertShellPage({
    super.key,
    this.title = '专家推荐',
  });

  final String title;

  @override
  State<ExpertShellPage> createState() => _ExpertShellPageState();
}

class _ExpertShellPageState extends State<ExpertShellPage> {
  bool _national = true;

  static const _fallback = [
    ExpertPost(id: 1, author: '红蓝分析师', title: '双色球 · 近期关注冷号回补', score: 92, gameCode: 'FCSSQ'),
    ExpertPost(id: 2, author: '和大乐透', title: '大乐透 · 前区跨度偏大', score: 88, gameCode: 'CJDLT'),
    ExpertPost(id: 3, author: '3D定位组', title: '福彩3D · 组和形态参考', score: 85, gameCode: 'FC3D'),
    ExpertPost(id: 4, author: '快乐8速递', title: '快乐8 · 区段均衡选号', score: 80, gameCode: 'FCKL8'),
  ];

  @override
  Widget build(BuildContext context) {
    final repo = LotteryRepository.instance;
    final draws = _national ? repo.nationalLatest() : repo.localLatest();
    final experts = repo.experts.isNotEmpty ? repo.experts : _fallback;
    final fromApi = repo.experts.isNotEmpty;

    return Scaffold(
      appBar: AppBar(title: Text(widget.title)),
      body: ListView(
        padding: EdgeInsets.fromLTRB(12.w, 12.h, 12.w, 28.h),
        children: [
          SegmentToggle(
            leftLabel: '全国彩',
            rightLabel: '地方彩',
            isLeftSelected: _national,
            onChanged: (v) => setState(() => _national = v),
          ),
          SizedBox(height: 12.h),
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
                  widget.title,
                  style: TextStyle(color: Colors.white, fontSize: 18.sp, fontWeight: FontWeight.w800),
                ),
                SizedBox(height: 6.h),
                Text(
                  fromApi ? '后台专家内容 · ${experts.length} 条' : '本地样例 · 接通接口后显示后台内容',
                  style: TextStyle(color: Colors.white70, fontSize: 12.sp),
                ),
              ],
            ),
          ),
          SizedBox(height: 14.h),
          Text('热门专家', style: TextStyle(fontSize: 15.sp, fontWeight: FontWeight.w800)),
          SizedBox(height: 10.h),
          for (final e in experts)
            Container(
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
                  CircleAvatar(
                    radius: 22.r,
                    backgroundColor: AppColors.primarySoft,
                    child: Text(
                      e.author.isNotEmpty ? e.author.substring(0, 1) : '专',
                      style: TextStyle(color: AppColors.primary, fontWeight: FontWeight.w800),
                    ),
                  ),
                  SizedBox(width: 12.w),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(e.author, style: TextStyle(fontSize: 14.sp, fontWeight: FontWeight.w700)),
                        SizedBox(height: 4.h),
                        Text(
                          e.summary.isNotEmpty ? '${e.title} · ${e.summary}' : e.title,
                          style: TextStyle(fontSize: 12.sp, color: AppColors.textSecondary),
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                        ),
                      ],
                    ),
                  ),
                  Text(
                    '${e.score}%',
                    style: TextStyle(fontSize: 14.sp, color: AppColors.primary, fontWeight: FontWeight.w800),
                  ),
                ],
              ),
            ),
          SizedBox(height: 8.h),
          Text('关联彩种', style: TextStyle(fontSize: 15.sp, fontWeight: FontWeight.w800)),
          SizedBox(height: 10.h),
          Wrap(
            spacing: 8.w,
            runSpacing: 8.h,
            children: [
              for (final d in draws.take(8))
                Container(
                  padding: EdgeInsets.symmetric(horizontal: 10.w, vertical: 8.h),
                  decoration: BoxDecoration(
                    color: AppColors.toolBg,
                    borderRadius: BorderRadius.circular(8.r),
                    border: Border.all(color: const Color(0xFFFFD6D6)),
                  ),
                  child: Text(
                    YiqicaiCatalog.shortNames[d.code] ?? d.name,
                    style: TextStyle(fontSize: 12.sp, color: AppColors.primary, fontWeight: FontWeight.w600),
                  ),
                ),
            ],
          ),
        ],
      ),
    );
  }
}

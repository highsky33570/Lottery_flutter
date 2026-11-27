import 'dart:async';

import 'package:material_ui/material_ui.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';

import '../../core/theme/app_colors.dart';
import '../../data/catalog/yiqicai_catalog.dart';
import '../../data/models/lottery_models.dart';
import '../../data/repositories/lottery_repository.dart';
import '../../widgets/lottery_ball.dart';
import '../../widgets/segment_toggle.dart';
import '../results/lottery_detail_page.dart';

/// 出球回放 — animated reveal of latest scraped numbers (shell until video API).
class ReplayPage extends StatefulWidget {
  const ReplayPage({super.key, this.initial});

  final LotteryDraw? initial;

  @override
  State<ReplayPage> createState() => _ReplayPageState();
}

class _ReplayPageState extends State<ReplayPage> {
  bool _national = true;
  LotteryDraw? _selected;
  int _revealed = 0;
  Timer? _timer;
  bool _playing = false;

  @override
  void initState() {
    super.initState();
    _selected = widget.initial ?? LotteryRepository.instance.nationalLatest().firstOrNull;
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  void _play() {
    final draw = _selected;
    if (draw == null) return;
    _timer?.cancel();
    setState(() {
      _revealed = 0;
      _playing = true;
    });
    _timer = Timer.periodic(const Duration(milliseconds: 420), (t) {
      if (!mounted) {
        t.cancel();
        return;
      }
      if (_revealed >= draw.numbers.length) {
        t.cancel();
        setState(() => _playing = false);
        return;
      }
      setState(() => _revealed++);
    });
  }

  @override
  Widget build(BuildContext context) {
    final repo = LotteryRepository.instance;
    final draws = _national ? repo.nationalLatest() : repo.localLatest();
    final draw = _selected;
    final name = draw == null
        ? '出球回放'
        : (YiqicaiCatalog.shortNames[draw.code] ?? draw.name);

    return Scaffold(
      appBar: AppBar(title: Text('$name出球回放')),
      body: ListView(
        padding: EdgeInsets.fromLTRB(12.w, 12.h, 12.w, 28.h),
        children: [
          SegmentToggle(
            leftLabel: '全国彩',
            rightLabel: '地方彩',
            isLeftSelected: _national,
            onChanged: (v) {
              setState(() {
                _national = v;
                final list = v ? repo.nationalLatest() : repo.localLatest();
                _selected = list.isEmpty ? null : list.first;
                _revealed = 0;
                _playing = false;
                _timer?.cancel();
              });
            },
          ),
          SizedBox(height: 12.h),
          SizedBox(
            height: 36.h,
            child: ListView.separated(
              scrollDirection: Axis.horizontal,
              itemCount: draws.length,
              separatorBuilder: (_, _) => SizedBox(width: 8.w),
              itemBuilder: (context, index) {
                final d = draws[index];
                final short = YiqicaiCatalog.shortNames[d.code] ?? d.name;
                final selected = d.code == draw?.code;
                return ChoiceChip(
                  label: Text(short),
                  selected: selected,
                  onSelected: (_) {
                    _timer?.cancel();
                    setState(() {
                      _selected = d;
                      _revealed = 0;
                      _playing = false;
                    });
                  },
                  selectedColor: AppColors.primarySoft,
                  labelStyle: TextStyle(
                    fontSize: 12.sp,
                    color: selected ? AppColors.primary : AppColors.textSecondary,
                    fontWeight: FontWeight.w600,
                  ),
                  side: BorderSide(color: selected ? AppColors.primary : AppColors.border),
                  backgroundColor: Colors.white,
                );
              },
            ),
          ),
          SizedBox(height: 16.h),
          if (draw == null)
            Center(
              child: Text('暂无开奖数据', style: TextStyle(color: AppColors.textMuted, fontSize: 13.sp)),
            )
          else ...[
            Container(
              width: double.infinity,
              padding: EdgeInsets.symmetric(vertical: 28.h, horizontal: 16.w),
              decoration: BoxDecoration(
                borderRadius: BorderRadius.circular(16.r),
                gradient: const LinearGradient(
                  colors: [Color(0xFF1A1A1A), Color(0xFF333333)],
                  begin: Alignment.topCenter,
                  end: Alignment.bottomCenter,
                ),
              ),
              child: Column(
                children: [
                  Text(
                    '${draw.issue} 期',
                    style: TextStyle(color: Colors.white70, fontSize: 13.sp),
                  ),
                  SizedBox(height: 18.h),
                  if (_revealed == 0 && !_playing)
                    Text(
                      '点击下方开始回放',
                      style: TextStyle(color: Colors.white54, fontSize: 13.sp),
                    )
                  else
                    LotteryBallRow(
                      numbers: draw.numbers.take(_revealed).toList(),
                      wrap: true,
                      ballSize: 36.w,
                    ),
                  SizedBox(height: 20.h),
                  Text(
                    '动画回放壳层 · 真实视频接口待接入',
                    style: TextStyle(color: Colors.white38, fontSize: 11.sp),
                  ),
                ],
              ),
            ),
            SizedBox(height: 16.h),
            Row(
              children: [
                Expanded(
                  child: FilledButton(
                    onPressed: _playing ? null : _play,
                    style: FilledButton.styleFrom(
                      backgroundColor: AppColors.primary,
                      padding: EdgeInsets.symmetric(vertical: 12.h),
                    ),
                    child: Text(_playing ? '回放中…' : '开始回放'),
                  ),
                ),
                SizedBox(width: 10.w),
                Expanded(
                  child: OutlinedButton(
                    onPressed: () {
                      Navigator.of(context).push(
                        MaterialPageRoute(builder: (_) => LotteryDetailPage(draw: draw)),
                      );
                    },
                    style: OutlinedButton.styleFrom(
                      foregroundColor: AppColors.primary,
                      side: const BorderSide(color: AppColors.primary),
                      padding: EdgeInsets.symmetric(vertical: 12.h),
                    ),
                    child: const Text('查看详情'),
                  ),
                ),
              ],
            ),
          ],
        ],
      ),
    );
  }
}

extension _FirstOrNull<E> on List<E> {
  E? get firstOrNull => isEmpty ? null : first;
}

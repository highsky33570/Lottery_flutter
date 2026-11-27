import 'package:material_ui/material_ui.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';

import '../../core/theme/app_colors.dart';
import '../../data/catalog/yiqicai_catalog.dart';
import '../../data/repositories/lottery_repository.dart';
import '../../widgets/segment_toggle.dart';
import 'rule_detail_page.dart';

class RulesPage extends StatefulWidget {
  const RulesPage({super.key});

  @override
  State<RulesPage> createState() => _RulesPageState();
}

class _RulesPageState extends State<RulesPage> {
  bool _national = true;

  @override
  Widget build(BuildContext context) {
    final repo = LotteryRepository.instance;
    final draws = _national ? repo.nationalLatest() : repo.localLatest();

    return Scaffold(
      appBar: AppBar(title: const Text('玩法规则')),
      body: ListView(
        padding: EdgeInsets.fromLTRB(12.w, 12.h, 12.w, 24.h),
        children: [
          SegmentToggle(
            leftLabel: '全国彩',
            rightLabel: '地方彩',
            isLeftSelected: _national,
            onChanged: (v) => setState(() => _national = v),
          ),
          SizedBox(height: 14.h),
          _SectionTitle(title: _national ? '全国彩' : '地方彩'),
          SizedBox(height: 10.h),
          GridView.builder(
            shrinkWrap: true,
            physics: const NeverScrollableScrollPhysics(),
            itemCount: draws.length,
            gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(
              crossAxisCount: 2,
              mainAxisSpacing: 10.h,
              crossAxisSpacing: 10.w,
              childAspectRatio: 2.6,
            ),
            itemBuilder: (context, index) {
              final d = draws[index];
              final name = YiqicaiCatalog.shortNames[d.code] ?? d.name;
              return InkWell(
                onTap: () {
                  Navigator.of(context).push(
                    MaterialPageRoute(
                      builder: (_) => RuleDetailPage(code: d.code, name: name),
                    ),
                  );
                },
                borderRadius: BorderRadius.circular(10.r),
                child: Container(
                  alignment: Alignment.center,
                  decoration: BoxDecoration(
                    color: AppColors.tagBg,
                    borderRadius: BorderRadius.circular(10.r),
                    border: Border.all(color: const Color(0xFFFFD6D6)),
                  ),
                  child: Text(
                    name,
                    style: TextStyle(
                      fontSize: 14.sp,
                      fontWeight: FontWeight.w600,
                      color: AppColors.primary,
                    ),
                  ),
                ),
              );
            },
          ),
        ],
      ),
    );
  }
}

class _SectionTitle extends StatelessWidget {
  const _SectionTitle({required this.title});

  final String title;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Container(
          width: 3.w,
          height: 14.h,
          decoration: BoxDecoration(
            color: AppColors.primary,
            borderRadius: BorderRadius.circular(2.r),
          ),
        ),
        SizedBox(width: 6.w),
        Text(title, style: TextStyle(fontSize: 16.sp, fontWeight: FontWeight.w700)),
      ],
    );
  }
}

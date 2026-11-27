import 'package:material_ui/material_ui.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';

import '../../core/theme/app_colors.dart';
import '../../data/catalog/rules_content.dart';

class RuleDetailPage extends StatelessWidget {
  const RuleDetailPage({
    super.key,
    required this.code,
    required this.name,
  });

  final String code;
  final String name;

  @override
  Widget build(BuildContext context) {
    final title = RulesContent.titleFor(code, name);
    final body = RulesContent.bodyFor(code, name);

    return Scaffold(
      appBar: AppBar(title: Text(title)),
      body: ListView(
        padding: EdgeInsets.fromLTRB(16.w, 16.h, 16.w, 28.h),
        children: [
          Container(
            padding: EdgeInsets.all(14.w),
            decoration: BoxDecoration(
              color: Colors.white,
              borderRadius: BorderRadius.circular(12.r),
              border: Border.all(color: AppColors.border),
              boxShadow: AppColors.cardShadow,
            ),
            child: Text(
              body,
              style: TextStyle(
                fontSize: 14.sp,
                height: 1.55,
                color: AppColors.textPrimary,
              ),
            ),
          ),
          SizedBox(height: 12.h),
          Text(
            '摘要仅供查阅 · 以官方公布规则为准',
            style: TextStyle(fontSize: 11.sp, color: AppColors.textMuted),
          ),
        ],
      ),
    );
  }
}

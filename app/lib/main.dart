import 'package:material_ui/material_ui.dart';
import 'package:flutter/services.dart';
import 'package:flutter_screenutil/flutter_screenutil.dart';

import 'core/config/app_config.dart';
import 'core/theme/app_colors.dart';
import 'core/theme/app_theme.dart';
import 'data/repositories/lottery_repository.dart';
import 'features/shell/main_shell.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await SystemChrome.setPreferredOrientations([
    DeviceOrientation.portraitUp,
  ]);
  await AppConfig.load();
  await LotteryRepository.instance.init();
  runApp(const CnLotteryApp());
}

class CnLotteryApp extends StatelessWidget {
  const CnLotteryApp({super.key});

  @override
  Widget build(BuildContext context) {
    return ScreenUtilInit(
      designSize: const Size(375, 812),
      minTextAdapt: true,
      splitScreenMode: true,
      builder: (context, child) {
        return MaterialApp(
          title: '一起开奖',
          debugShowCheckedModeBanner: false,
          theme: AppTheme.light(),
          home: child,
        );
      },
      child: const MainShell(),
    );
  }
}

/// Used by tests that pump before assets are available.
class BootstrapApp extends StatefulWidget {
  const BootstrapApp({super.key});

  @override
  State<BootstrapApp> createState() => _BootstrapAppState();
}

class _BootstrapAppState extends State<BootstrapApp> {
  late final Future<void> _boot;

  @override
  void initState() {
    super.initState();
    _boot = () async {
      await AppConfig.load();
      await LotteryRepository.instance.init();
    }();
  }

  @override
  Widget build(BuildContext context) {
    return ScreenUtilInit(
      designSize: const Size(375, 812),
      minTextAdapt: true,
      splitScreenMode: true,
      builder: (context, _) {
        return MaterialApp(
          title: '一起开奖',
          debugShowCheckedModeBanner: false,
          theme: AppTheme.light(),
          home: FutureBuilder<void>(
            future: _boot,
            builder: (context, snap) {
              if (snap.connectionState != ConnectionState.done) {
                return const Scaffold(
                  body: Center(
                    child: CircularProgressIndicator(color: AppColors.primary),
                  ),
                );
              }
              if (snap.hasError) {
                return Scaffold(
                  body: Center(child: Text('数据加载失败: ${snap.error}')),
                );
              }
              return const MainShell();
            },
          ),
        );
      },
    );
  }
}

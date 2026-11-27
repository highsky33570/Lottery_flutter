import 'package:material_ui/material_ui.dart';

import 'placeholder_page.dart';
import '../boot/boot_numbers_page.dart';
import '../expert/expert_shell_page.dart';
import '../live/live_shell_page.dart';
import '../replay/replay_page.dart';
import '../rules/rules_page.dart';

void openModule(BuildContext context, String id, String title) {
  final Widget page;
  switch (id) {
    case 'rules':
      page = const RulesPage();
      break;
    case 'boot':
      page = const BootNumbersPage();
      break;
    case 'replay':
      page = const ReplayPage();
      break;
    case 'expert':
    case 'topic':
    case 'master':
      page = ExpertShellPage(title: title);
      break;
    case 'live':
      page = LiveShellPage(title: title);
      break;
    default:
      page = PlaceholderPage(
        title: title,
        subtitle: '该模块需要内容/视频接口，将在后续版本接入',
      );
  }
  Navigator.of(context).push(MaterialPageRoute(builder: (_) => page));
}

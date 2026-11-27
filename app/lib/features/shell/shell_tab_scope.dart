import 'package:material_ui/material_ui.dart';

/// Lets nested pages switch the bottom tab (e.g. Home「更多」→ 开奖).
class ShellTabScope extends InheritedWidget {
  const ShellTabScope({
    super.key,
    required this.selectTab,
    this.restartAutoRefresh,
    required super.child,
  });

  final void Function(int index) selectTab;
  final VoidCallback? restartAutoRefresh;

  static ShellTabScope? maybeOf(BuildContext context) {
    return context.dependOnInheritedWidgetOfExactType<ShellTabScope>();
  }

  static void go(BuildContext context, int index) {
    maybeOf(context)?.selectTab(index);
  }

  static void refreshTimer(BuildContext context) {
    maybeOf(context)?.restartAutoRefresh?.call();
  }

  @override
  bool updateShouldNotify(ShellTabScope oldWidget) =>
      selectTab != oldWidget.selectTab ||
      restartAutoRefresh != oldWidget.restartAutoRefresh;
}

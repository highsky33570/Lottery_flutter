import 'dart:convert';

import 'package:flutter/services.dart';

/// Bundled scrape fixtures under assets/data/.
class FixtureLoader {
  static const catalogAsset = 'assets/data/catalog.json';
  static const latestAsset = 'assets/data/latest.json';
  static const historyAsset = 'assets/data/history_bundle.json';
  static const extrasAsset = 'assets/data/home_extras.json';

  Future<Map<String, dynamic>> catalog() async =>
      json.decode(await rootBundle.loadString(catalogAsset)) as Map<String, dynamic>;

  Future<Map<String, dynamic>> latest() async =>
      json.decode(await rootBundle.loadString(latestAsset)) as Map<String, dynamic>;

  Future<Map<String, dynamic>> historyBundle() async =>
      json.decode(await rootBundle.loadString(historyAsset)) as Map<String, dynamic>;

  Future<Map<String, dynamic>> homeExtras() async =>
      json.decode(await rootBundle.loadString(extrasAsset)) as Map<String, dynamic>;
}

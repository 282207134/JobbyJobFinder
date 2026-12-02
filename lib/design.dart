import 'dart:convert';

import 'package:flutter/services.dart';

enum Role { candidate, employer }

class DesignCatalog {
  DesignCatalog(this.screens);

  static Future<DesignCatalog> load() async {
    final source = await rootBundle.loadString('assets/design/screens.json');
    final rows = jsonDecode(source) as List<dynamic>;
    return DesignCatalog({
      for (final row in rows)
        (row as Map<String, dynamic>)['id'] as String: DesignScreen(row),
    });
  }

  final Map<String, DesignScreen> screens;

  String home(Role role) => role == Role.candidate ? '164:2084' : '128:3119';
}

class DesignScreen {
  DesignScreen(Map<String, dynamic> row)
    : id = row['id'] as String,
      title = row['title'] as String,
      role = Role.values.byName(row['role'] as String),
      height = (row['height'] as num).toDouble(),
      color = Color(row['color'] as int),
      asset = row['asset'] as String,
      footer = row['footer'] as String?,
      footerHeight = (row['footerHeight'] as num? ?? 0).toDouble(),
      controls = [
        for (final item in row['controls'] as List<dynamic>)
          DesignControl(item as List<dynamic>),
      ];

  final String id;
  final String title;
  final Role role;
  final double height;
  final Color color;
  final String asset;
  final String? footer;
  final double footerHeight;
  final List<DesignControl> controls;

  String get fileName => id.replaceAll(':', '-');
  bool get hasTabs => footerHeight > 36;
  bool get isLong => height > 830;
}

class DesignControl {
  DesignControl(List<dynamic> row)
    : bounds = Rect.fromLTWH(
        (row[0] as num).toDouble(),
        (row[1] as num).toDouble(),
        (row[2] as num).toDouble(),
        (row[3] as num).toDouble(),
      ),
      label = row[4] as String,
      action = row[5] as String,
      value = row[6] as String? ?? '',
      footer = row.length > 7 && row[7] == true;

  final Rect bounds;
  final String label;
  final String action;
  final String value;
  final bool footer;
}

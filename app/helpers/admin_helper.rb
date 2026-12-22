module AdminHelper
  def admin_nav_link(label, path)
    link_to label, path, class: "item #{'active' if current_page?(path)}"
  end

  def percent_change(current, previous)
    return if previous.to_d.zero?

    ((current - previous) * 100 / previous.to_d).round
  end

  def change_label(current, previous, period)
    change = percent_change(current, previous)
    return "Nothing to compare with #{period}" if change.nil?
    return "Same as #{period}" if change.zero?

    "#{change.positive? ? '▲' : '▼'} #{change.abs}% vs #{period}"
  end
end

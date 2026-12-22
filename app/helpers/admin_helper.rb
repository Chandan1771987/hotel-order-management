module AdminHelper
  def admin_nav_link(label, path)
    link_to label, path, class: "item #{'active' if current_page?(path)}"
  end
end

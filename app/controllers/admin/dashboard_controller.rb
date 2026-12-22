class Admin::DashboardController < Admin::BaseController
  def show
    report = SalesReport.for_day(Time.zone.today)
    @today = report.summary
    @yesterday = report.previous.summary
    @open_counts = Order.open.group(:status).count
    @open_orders = Order.open.includes(:menu_item, :customer_info).order(:created_at).limit(10)
    @unavailable_items = MenuItem.where(available: false).order(:name)
  end
end

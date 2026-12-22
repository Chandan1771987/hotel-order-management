class Admin::AnalyticsController < Admin::BaseController
  include DateRanged

  before_action :load_report

  def show
    @days = @report.daily
    @hours = @report.by_hour
    @categories = @report.by_category
    @order_types = @report.by_order_type
    @busiest_hour = @hours.max_by { |_hour, row| row.orders }
    @best_day = @days.max_by { |_date, row| row.sales }
  end
end

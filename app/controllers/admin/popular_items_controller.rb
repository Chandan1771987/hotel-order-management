class Admin::PopularItemsController < Admin::BaseController
  include DateRanged

  before_action :load_report

  def index
    @popular = PopularItemsReport.new(@report)
  end
end
